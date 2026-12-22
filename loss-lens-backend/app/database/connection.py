from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.config import settings

url = settings.database_url
engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}, future=True)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, _):
    if url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
