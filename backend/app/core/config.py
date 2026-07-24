from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Cấu hình ứng dụng, đọc từ biến môi trường / file .env (xem .env.example)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql+psycopg://tttn:tttn_dev_password@localhost:5432/tttn"

    # JWT (BR-10)
    jwt_secret_key: str = "CHANGE_ME_DEV_ONLY_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # CORS (frontend Vite dev server)
    cors_origins: list[str] = ["http://localhost:5173"]

    # Media storage (ảnh enrollment / unknown capture)
    media_root: str = "../data"


settings = Settings()
