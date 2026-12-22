from pathlib import Path
import hashlib
import uuid


def safe_filename(name: str) -> str:
    return "".join(c for c in Path(name).name if c.isalnum() or c in "._- ").strip() or "evidence"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save_evidence(ticket_id: str, data: bytes, original_filename: str, data_dir: Path) -> tuple[Path, str, str]:
    from app.config import settings
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise ValueError("Evidence file exceeds configured upload size")
    directory = folder(data_dir,ticket_id)
    directory.mkdir(parents=True, exist_ok=True)
    internal = uuid.uuid4().hex
    target = directory / internal
    with target.open("xb") as stream: stream.write(data)
    return target, internal, sha256_bytes(data)

from fastapi import HTTPException
from app.config import settings

def folder(data_dir,ticket_id):
    path=data_dir.resolve()/"evidence"/ticket_id
    if path.resolve()!=path or path.parent!=data_dir.resolve()/"evidence":
        raise HTTPException(409,"Unsafe storage path")
    return path

def checked_bytes(row):
    directory=folder(settings.data_path,row.ticket_id)
    path=directory/row.stored_filename
    if path.resolve()!=path or path.parent!=directory or not path.is_file():
        raise HTTPException(404,"Evidence unavailable")
    data=path.read_bytes()
    if sha256_bytes(data)!=row.sha256: raise HTTPException(409,"Corrupt evidence")
    return data

def validate_upload(name,mime,kind,data):
    types={"image/jpeg":({".jpg",".jpeg"},bytes.fromhex("ffd8ff")),"image/png":({".png"},bytes.fromhex("89504e470d0a1a0a")),"application/pdf":({".pdf"},b"%PDF-"),"text/plain":({".txt"},b"")}
    extensions,magic=types.get(mime,(set(),b""))
    if not name or len(name)>180 or name!=safe_filename(name) or ".." in name or Path(name).suffix.lower() not in extensions or not data or not data.startswith(magic) or kind not in {"PHOTO","REPORT","DOCUMENT","NOTE","OTHER","METER_READING"}:
        raise HTTPException(422,"Unsupported evidence")
    if mime=="text/plain":
        try:
            data.decode("utf8")
            if bytes([0]) in data: raise ValueError()
        except ValueError: raise HTTPException(422,"Expected UTF-8 text")
