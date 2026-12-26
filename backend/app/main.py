import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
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


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if (
        request.method == "GET"
        and response.status_code == 200
        and request.url.path.startswith("/api/v1/public/")
        and not request.url.path.startswith("/api/v1/public/go/")
    ):
        response.headers.setdefault("Cache-Control", "public, s-maxage=120, stale-while-revalidate=600")
    return response


app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

app.include_router(public_router)
app.include_router(admin_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "airfryer-viet-backend", "env": settings.APP_ENV}
