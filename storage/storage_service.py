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


class S3StorageService(BaseStorageService):
    """
    Production-ready S3 / S3-compatible (MinIO, Cloudflare R2, AWS S3) Object Storage provider.
    Falls back gracefully to LocalStorageService if boto3 or credentials are missing.
    """
    def __init__(self):
        self.endpoint_url = os.getenv("STORAGE_ENDPOINT")
        self.bucket = os.getenv("STORAGE_BUCKET", "spectacle-advisor")
        self.access_key = os.getenv("STORAGE_ACCESS_KEY")
        self.secret_key = os.getenv("STORAGE_SECRET_KEY")
        self.local_fallback = LocalStorageService()
        self._s3_client = None

        if self.access_key and self.secret_key:
            try:
                import boto3
                self._s3_client = boto3.client(
                    "s3",
                    endpoint_url=self.endpoint_url,
                    aws_access_key_id=self.access_key,
                    aws_secret_access_key=self.secret_key
                )
            except Exception as e:
                print(f"[Storage] S3 initialization notice: {e}, falling back to local storage.")
                self._s3_client = None

    async def save_file(self, content: bytes, filename: str, subfolder: str = "temp") -> str:
        if not self._s3_client:
            return await self.local_fallback.save_file(content, filename, subfolder)

        ext = Path(filename).suffix.lower() or ".jpg"
        unique_name = f"{uuid.uuid4().hex}{ext}"
        key = f"uploads/{subfolder}/{unique_name}"

        try:
            self._s3_client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=content,
                ContentType="image/jpeg" if ext in [".jpg", ".jpeg"] else "image/png"
            )
            if self.endpoint_url:
                return f"{self.endpoint_url.rstrip('/')}/{self.bucket}/{key}"
            return f"https://{self.bucket}.s3.amazonaws.com/{key}"
        except Exception as e:
            print(f"[Storage] S3 save error: {e}, using local fallback.")
            return await self.local_fallback.save_file(content, filename, subfolder)

    async def delete_file(self, uri: str) -> bool:
        if not self._s3_client:
            return await self.local_fallback.delete_file(uri)

        try:
            # Parse S3 key from URI
            key = uri.split(f"/{self.bucket}/")[-1] if f"/{self.bucket}/" in uri else uri.lstrip("/")
            self._s3_client.delete_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return await self.local_fallback.delete_file(uri)

    def get_local_path(self, uri: str) -> Optional[str]:
        return self.local_fallback.get_local_path(uri)


def get_storage_service() -> BaseStorageService:
    if os.getenv("STORAGE_ACCESS_KEY") and os.getenv("STORAGE_SECRET_KEY"):
        return S3StorageService()
    return LocalStorageService()


# Global singleton instance
storage_service = get_storage_service()

