"""Armazenamento de anexos do chat (S3-compatível: Backblaze B2, R2, MinIO).

Sem configuração usa o disco local (útil para teste). Em produção, configure as
variáveis ``OBJECT_STORAGE_*`` para o bucket. O código é o mesmo para Backblaze
B2 e Cloudflare R2, que falam S3.
"""

from __future__ import annotations

import asyncio
import os
import re
import uuid
from pathlib import Path
from typing import Optional


def _safe_name(name: str, limit: int = 80) -> str:
    name = (name or "arquivo").strip().replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
    return (name or "arquivo")[:limit]


class Storage:
    def __init__(self) -> None:
        self.endpoint = os.environ.get("OBJECT_STORAGE_ENDPOINT", "").strip()
        self.region = os.environ.get("OBJECT_STORAGE_REGION", "").strip() or "us-east-1"
        self.bucket = os.environ.get("OBJECT_STORAGE_BUCKET", "").strip()
        self.key_id = os.environ.get("OBJECT_STORAGE_KEY_ID", "").strip()
        self.app_key = os.environ.get("OBJECT_STORAGE_APP_KEY", "").strip()
        self.prefix = (
            os.environ.get("OBJECT_STORAGE_PREFIX", "chat").strip().strip("/") or "chat"
        )
        support_dir = Path(
            os.environ.get("SIMNAV_SUPPORT_DIR", "recordings/support")
        ).resolve()
        self.local_dir = support_dir / "chat_uploads"
        self.local_dir.mkdir(parents=True, exist_ok=True)
        self.public_base = (
            os.environ.get("SIMNAV_PUBLIC_BASE_URL")
            or os.environ.get("RENDER_EXTERNAL_URL")
            or ""
        ).rstrip("/")

        self.enabled = bool(
            self.endpoint and self.bucket and self.key_id and self.app_key
        )
        self.s3 = None
        if self.enabled:
            import boto3  # importado só quando há bucket configurado

            self.s3 = boto3.client(
                "s3",
                endpoint_url=self.endpoint,
                region_name=self.region,
                aws_access_key_id=self.key_id,
                aws_secret_access_key=self.app_key,
            )

    def build_key(self, conversation_id: str, filename: str) -> str:
        conv = re.sub(r"[^A-Za-z0-9_-]+", "_", conversation_id or "conv")
        return f"{self.prefix}/{conv}/{uuid.uuid4().hex}-{_safe_name(filename)}"

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        if self.enabled and self.s3:
            await asyncio.to_thread(
                self.s3.put_object,
                Bucket=self.bucket,
                Key=key,
                Body=data,
                ContentType=content_type or "application/octet-stream",
            )
            return
        path = self.local_dir / key
        path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, data)

    async def url(self, key: str, expires: int = 86400) -> str:
        if self.enabled and self.s3:
            return await asyncio.to_thread(
                self.s3.generate_presigned_url,
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires,
            )
        return f"{self.public_base}/api/chat/files/{key}"

    def local_path(self, key: str) -> Optional[Path]:
        """Resolve um caminho local com proteção contra path traversal."""
        if self.enabled or not key:
            return None
        try:
            path = (self.local_dir / key).resolve()
            path.relative_to(self.local_dir)
        except (OSError, ValueError):
            return None
        return path if path.is_file() else None
