from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
MEDIA_DIR = STORAGE_DIR / "media"
THUMB_DIR = MEDIA_DIR / "thumbs"


class Settings(BaseSettings):
    APP_NAME: str = "AirFryer Việt"
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev_only_airfryer_viet_secret_key_change_in_prod_2026"
    ENCRYPTION_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    INITIAL_ADMIN_EMAIL: str = "admin@airfryerviet.vn"
    INITIAL_ADMIN_PASSWORD: str = "Admin@AirFryer2026!"
    INITIAL_ADMIN_NAME: str = "Quản trị viên AirFryer Việt"
    SEED_DEMO_DATA: bool = True

    DATABASE_URL: str = f"sqlite:///{(STORAGE_DIR / 'airfryer_viet.db').as_posix()}"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    SYNC_RUNNER_MODE: str = "embedded"

    SHOPEE_AFFILIATE_ENDPOINT: str = "https://open-api.affiliate.shopee.vn/graphql"

    NEXT_PUBLIC_SITE_URL: str = "http://localhost:3000"
    NEXT_PUBLIC_API_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    AI_PROVIDER: str = "local_hybrid"
    AI_API_KEY: str = ""
    AI_MODEL: str = ""

    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR / ".env"), str(BASE_DIR.parent / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
THUMB_DIR.mkdir(parents=True, exist_ok=True)
