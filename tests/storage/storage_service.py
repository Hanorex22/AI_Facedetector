import os
import uuid
import shutil
from abc import ABC, abstractmethod
from typing import Optional, Tuple
from pathlib import Path

class BaseStorageService(ABC):
    @abstractmethod
    async def save_file(self, content: bytes, filename: str, subfolder: str = "temp") -> str:
        """Save file bytes and return relative or public URI."""
        pass

    @abstractmethod
    async def delete_file(self, uri: str) -> bool:
        """Delete file from storage."""
        pass

    @abstractmethod
    def get_local_path(self, uri: str) -> Optional[str]:
        """Return local filesystem path if available."""
        pass


class LocalStorageService(BaseStorageService):
    def __init__(self, base_dir: Optional[str] = None):
        if base_dir:
            self.base_path = Path(base_dir)
        else:
            self.base_path = Path(__file__).resolve().parent.parent / "storage"
        self.uploads_path = self.base_path / "uploads"
        self.frames_path = self.base_path / "frames"
        self.uploads_path.mkdir(parents=True, exist_ok=True)
        self.frames_path.mkdir(parents=True, exist_ok=True)

    async def save_file(self, content: bytes, filename: str, subfolder: str = "temp") -> str:
        target_dir = self.uploads_path / subfolder
        target_dir.mkdir(parents=True, exist_ok=True)

        ext = Path(filename).suffix.lower() or ".jpg"
        unique_name = f"{uuid.uuid4().hex}{ext}"
        dest_file = target_dir / unique_name

        with open(dest_file, "wb") as f:
            f.write(content)

        return f"/storage/uploads/{subfolder}/{unique_name}"

    async def delete_file(self, uri: str) -> bool:
        try:
            rel_path = uri.lstrip("/")
            if rel_path.startswith("storage/"):
                rel_path = rel_path[len("storage/"):]
            full_path = self.base_path / rel_path
            if full_path.exists():
                os.remove(full_path)
                return True
        except Exception:
            pass
        return False

    def get_local_path(self, uri: str) -> Optional[str]:
        rel_path = uri.lstrip("/")
        if rel_path.startswith("storage/"):
            rel_path = rel_path[len("storage/"):]
        full_path = self.base_path / rel_path
        if full_path.exists():
            return str(full_path)
        return None


# Global singleton instance
storage_service = LocalStorageService()
