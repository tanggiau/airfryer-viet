from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "airfryer_viet",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "sync-prices-every-6h": {
            "task": "app.core.celery_app.run_scheduled_sync",
            "schedule": 6 * 3600,
            "args": ("price_sync",),
        },
        "check-links-every-12h": {
            "task": "app.core.celery_app.run_scheduled_sync",
            "schedule": 12 * 3600,
            "args": ("link_check",),
        },
        "sync-product-info-every-24h": {
            "task": "app.core.celery_app.run_scheduled_sync",
            "schedule": 24 * 3600,
            "args": ("product_info_sync",),
        },
        "check-images-every-24h": {
            "task": "app.core.celery_app.run_scheduled_sync",
            "schedule": 24 * 3600,
            "args": ("image_check",),
        },
    },
)


@celery_app.task(name="app.core.celery_app.run_scheduled_sync", bind=True, max_retries=2)
def run_scheduled_sync(self, job_type: str):
    from app.core.database import SessionLocal
    from app.services.sync_service import execute_sync_job

    db = SessionLocal()
    try:
        job = execute_sync_job(db, job_type=job_type, trigger_source="scheduler")
        return {"job_id": job.id if job else None, "status": job.status if job else "skipped"}
    finally:
        db.close()
