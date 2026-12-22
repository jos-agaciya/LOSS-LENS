from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LOSS-LENS Odisha"
    app_version: str = "1.1.0"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "sqlite:///./data/database/loss_lens.db"
    data_dir: str = "./data"
    dataset_mode: str = "simulated"
    integration_mode: str = "mock"
    demo_mode: bool = False
    demo_seed: int = 42
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"])
    log_level: str = "INFO"
    max_upload_size_mb: int = Field(10,gt=0)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)

    @property
    def secret_key(self) -> str:
        if self.demo_mode and self.app_env not in ("development","demo","test"):
            raise RuntimeError("Demo disabled in production")
        if not self.demo_mode and (len(self.jwt_secret_key)<32 or self.jwt_secret_key=="local-demo-only-change-for-production"):
            raise RuntimeError("Configure a private JWT_SECRET_KEY of at least 32 characters")
        if self.jwt_secret_key:
            return self.jwt_secret_key
        if self.demo_mode:
            return "local-demo-only-change-for-production"
        raise RuntimeError("JWT_SECRET_KEY is required outside explicit demo mode")

settings = Settings()
