import asyncio
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.public import router as public_router
from app.core.config import MEDIA_DIR, settings
from app.core.database import Base, SessionLocal, engine, ensure_multisource_columns
import app.models  # noqa: F401
from app.seed import seed_initial_data
from app.services.sync_service import embedded_sync_scheduler_loop


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_multisource_columns()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    stop_event = asyncio.Event()
    scheduler_task = None
    if settings.SYNC_RUNNER_MODE == "embedded":
        scheduler_task = asyncio.create_task(embedded_sync_scheduler_loop(stop_event))

    yield

    stop_event.set()
    if scheduler_task:
        scheduler_task.cancel()


app = FastAPI(
    title="AirFryer Việt API",
    description="Shopee Affiliate Platform – Product Sync & SEO Commerce Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Lightweight in-memory TTL cache for public GET endpoints (eliminates N+1 DB latency)
_PUBLIC_CACHE: dict[str, tuple[float, bytes, str]] = {}
_PUBLIC_CACHE_TTL_SEC = 120.0
_PUBLIC_CACHE_MAX_ENTRIES = 256


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    path = request.url.path
    method = request.method

    # Auto-invalidate public cache on any admin write operation
    if method in ("POST", "PUT", "PATCH", "DELETE") and path.startswith("/api/v1/admin/"):
        _PUBLIC_CACHE.clear()

    is_cacheable_public = (
        method == "GET"
        and path.startswith("/api/v1/public/")
        and not path.startswith("/api/v1/public/go/")
    )
    cache_key = f"{path}?{request.url.query}" if request.url.query else path

    if is_cacheable_public:
        hit = _PUBLIC_CACHE.get(cache_key)
        if hit and (time.monotonic() - hit[0]) < _PUBLIC_CACHE_TTL_SEC:
            return Response(
                content=hit[1],
                status_code=200,
                media_type=hit[2],
                headers={
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "SAMEORIGIN",
                    "Referrer-Policy": "strict-origin-when-cross-origin",
                    "Cache-Control": "public, s-maxage=120, stale-while-revalidate=600",
                    "X-AFV-Cache": "HIT",
                },
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    if is_cacheable_public and response.status_code == 200:
        body = b""
        async for chunk in response.body_iterator:
            body += chunk
        media_type = response.media_type or "application/json"
        if len(_PUBLIC_CACHE) >= _PUBLIC_CACHE_MAX_ENTRIES:
            _PUBLIC_CACHE.clear()
        _PUBLIC_CACHE[cache_key] = (time.monotonic(), body, media_type)
        headers = dict(response.headers)
        headers["Cache-Control"] = "public, s-maxage=120, stale-while-revalidate=600"
        headers["X-AFV-Cache"] = "MISS"
        headers.pop("content-length", None)
        return Response(content=body, status_code=200, media_type=media_type, headers=headers)

    return response


app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

app.include_router(public_router)
app.include_router(admin_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "airfryer-viet-backend", "env": settings.APP_ENV}
