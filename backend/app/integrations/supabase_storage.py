import logging
import os
import re
from pathlib import Path
from typing import Optional

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def _sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "document.pdf")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:150] or "document.pdf"


class StorageService:
    """
    Stores uploaded research PDFs and avatars in Supabase Storage when configured,
    with a private local-disk fallback for local development and tests.
    """

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    @property
    def is_supabase_storage_configured(self) -> bool:
        url = (self.settings.SUPABASE_URL or "").strip()
        key = (self.settings.SUPABASE_SERVICE_ROLE_KEY or "").strip()
        if not url or not key:
            return False
        if "your-project-ref" in url or "your-supabase" in key:
            return False
        return True

    def _get_supabase_client(self):
        from supabase import create_client
        return create_client(self.settings.SUPABASE_URL, self.settings.SUPABASE_SERVICE_ROLE_KEY)

    def upload_private_document(self, user_id: str, doc_id: str, filename: str, content: bytes) -> str:
        safe_name = _sanitize_filename(filename)
        storage_path = f"{user_id}/{doc_id}/{safe_name}"

        if self.is_supabase_storage_configured:
            client = self._get_supabase_client()
            client.storage.from_(self.settings.SUPABASE_STORAGE_BUCKET).upload(
                path=storage_path,
                file=content,
                file_options={"content-type": "application/pdf", "upsert": "true"},
            )
            return storage_path

        local_root = Path(self.settings.LOCAL_UPLOAD_DIR)
        target = local_root / storage_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return storage_path

    def delete_private_document(self, storage_path: str) -> None:
        if not storage_path:
            return
        if self.is_supabase_storage_configured:
            try:
                client = self._get_supabase_client()
                client.storage.from_(self.settings.SUPABASE_STORAGE_BUCKET).remove([storage_path])
            except Exception as exc:
                logger.warning("Supabase Storage delete failed: %s", type(exc).__name__)
            return

        target = Path(self.settings.LOCAL_UPLOAD_DIR) / storage_path
        if target.exists():
            target.unlink(missing_ok=True)

    def get_signed_document_url(self, storage_path: str, expires_in: int = 300) -> Optional[str]:
        if not self.is_supabase_storage_configured:
            return None
        try:
            client = self._get_supabase_client()
            res = client.storage.from_(self.settings.SUPABASE_STORAGE_BUCKET).create_signed_url(
                storage_path, expires_in
            )
            if isinstance(res, dict):
                return res.get("signedURL") or res.get("signedUrl")
        except Exception as exc:
            logger.warning("Failed to create signed URL: %s", type(exc).__name__)
        return None

