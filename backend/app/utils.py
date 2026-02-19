import hashlib
import os
from fastapi import UploadFile, HTTPException
from .config import settings

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

def get_file_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()

def validate_file(file: UploadFile) -> None:
    ext = get_file_extension(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

def generate_file_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()

def save_upload_file(file: UploadFile, destination: str) -> None:
    try:
        file.file.seek(0)
        with open(destination, "wb") as buffer:
            content = file.file.read()
            buffer.write(content)
    finally:
        file.file.seek(0)

def ensure_upload_dir():
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)