from pathlib import Path
from typing import Protocol

from app.core.config import settings
from app.services.errors import NotFoundError, ValidationError

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class StorageBackend(Protocol):
    def save(self, key: str, data: bytes) -> str: ...

    def read(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...


class LocalStorageBackend:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir.resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_key(self, key: str) -> Path:
        clean_key = key.lstrip("/\\")
        target = (self.root_dir / clean_key).resolve()
        if not target.is_relative_to(self.root_dir):
            raise ValidationError("Invalid storage path")
        return target

    def save(self, key: str, data: bytes) -> str:
        target = self._resolve_key(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def read(self, key: str) -> bytes:
        target = self._resolve_key(key)
        if not target.is_file():
            raise NotFoundError("Stored file not found")
        return target.read_bytes()

    def delete(self, key: str) -> None:
        target = self._resolve_key(key)
        if target.is_file():
            target.unlink()


def get_storage_backend() -> StorageBackend:
    upload_path = Path(settings.UPLOAD_DIR)
    if not upload_path.is_absolute():
        upload_path = BACKEND_ROOT / upload_path
    return LocalStorageBackend(upload_path)
