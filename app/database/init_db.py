from app.database.base import Base
from app.database.connection import engine
from app.models import user, pipeline_run, finding, ticket, evidence, audit_log
from pathlib import Path
from app.config import settings


def init_db() -> None:
    settings.data_path.mkdir(parents=True, exist_ok=True)
    (settings.data_path / "database").mkdir(parents=True, exist_ok=True)
    (settings.data_path / "runs").mkdir(parents=True, exist_ok=True)
    (settings.data_path / "evidence").mkdir(parents=True, exist_ok=True)
    (settings.data_path / "raw").mkdir(parents=True, exist_ok=True)
    (settings.data_path / "processed").mkdir(parents=True, exist_ok=True)
    (settings.data_path / "fixtures").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
