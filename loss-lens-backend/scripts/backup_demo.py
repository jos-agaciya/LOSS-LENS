"""Run with the service stopped. Copy the entire local tree, including SQLite WAL."""
import shutil,sqlite3,hashlib
from pathlib import Path
from datetime import datetime,timezone
from app.config import settings
from sqlalchemy.engine import make_url

def backup():
    source=settings.data_path.resolve()
    database=Path(make_url(settings.database_url).database).resolve()
    relative=database.relative_to(source)
    destination=Path("backups").resolve()/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if destination.is_relative_to(source) or not database.is_file():
        raise RuntimeError("Check backup path and SQLite file")
    shutil.copytree(source,destination)
    for path in source.rglob("*"):
        if path.is_file():
            def digest(p):
                with p.open("rb") as f: return hashlib.file_digest(f,"sha256").digest()
            if digest(path)!=digest(destination/path.relative_to(source)):
                raise RuntimeError("Inconsistent snapshot. Stop all writers and repeat.")
    with sqlite3.connect((destination/relative).as_uri()+"?mode=ro",uri=True) as db:
        if db.execute("pragma integrity_check").fetchone()!=("ok",):
            raise RuntimeError("Backup integrity failed")
    print(destination)

if __name__=="__main__": backup()
