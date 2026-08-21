from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Cấu hình ứng dụng, đọc từ biến môi trường / file .env (xem .env.example)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql+psycopg://tttn:tttn_dev_password@localhost:5433/tttn"

    # JWT (BR-10)
    jwt_secret_key: str = "CHANGE_ME_DEV_ONLY_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # CORS (frontend Vite dev server)
    cors_origins: list[str] = ["http://localhost:5173"]

    # Media storage (ảnh enrollment / unknown capture)
    media_root: str = str(PROJECT_ROOT / "data")
    invitation_expire_hours: int = 24
    public_submit_rate_limit: int = 10
    demo_mode: bool = False
    password_reset_expire_minutes: int = 30
    password_reset_debug_return_token: bool = False
    password_reset_base_url: str = "http://localhost:5173/reset-password"
    smtp_enabled: bool = False
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_use_tls: bool = True
    anti_spoof_enabled: bool = False
    anti_spoof_mode: str = "monitor"
    anti_spoof_model_path: str | None = None
    anti_spoof_threshold: float = 0.5
    telegram_enabled: bool = False
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    telegram_max_retries: int = 3
    esp32_device_token: str | None = None
    insightface_root: str = str(Path.home() / ".insightface")


settings = Settings()
