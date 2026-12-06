"""Local upload storage boundary."""
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings


class StorageService:
    """Write bounded uploads to a non-public directory."""
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def save(self, upload: UploadFile, suffix: str) -> tuple[str, int]:
        target_dir = Path(self.settings.upload_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{uuid.uuid4()}{suffix}"
        size = 0
        try:
            with target.open("xb") as output:
                while chunk := await upload.read(1024 * 1024):
                    size += len(chunk)
                    if size > self.settings.max_upload_bytes:
                        raise ValueError("File exceeds upload limit")
                    output.write(chunk)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()
        return str(target), size
