"""
File validation helpers: extension whitelisting and size limits.
"""
from fastapi import UploadFile

from app.config.settings import get_settings

settings = get_settings()


class FileValidationError(Exception):
    pass


def get_file_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def validate_file(file: UploadFile, file_bytes: bytes) -> str:
    """Validates extension and size. Returns the normalized file extension."""
    ext = get_file_extension(file.filename or "")

    if ext not in settings.allowed_file_types_list:
        raise FileValidationError(
            f"Unsupported file type '.{ext}'. Allowed types: {', '.join(settings.allowed_file_types_list)}"
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) == 0:
        raise FileValidationError("Uploaded file is empty.")
    if len(file_bytes) > max_bytes:
        raise FileValidationError(f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB.")

    return ext
