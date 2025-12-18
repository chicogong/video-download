"""Tencent Cloud COS storage service."""

import os
from datetime import datetime

from qcloud_cos import CosConfig, CosS3Client

from app.config import settings


class StorageService:
    """Service for uploading files to Tencent Cloud COS."""

    def __init__(self):
        """Initialize the COS client."""
        self._client: CosS3Client | None = None

    @property
    def client(self) -> CosS3Client:
        """Get or create COS client (lazy initialization)."""
        if self._client is None:
            # Validate credentials
            if not settings.cos_secret_id or not settings.cos_secret_key:
                raise ValueError(
                    "COS credentials not configured: cos_secret_id and cos_secret_key are required"
                )
            if not settings.cos_bucket:
                raise ValueError("COS bucket not configured: cos_bucket is required")

            config = CosConfig(
                Region=settings.cos_region,
                SecretId=settings.cos_secret_id,
                SecretKey=settings.cos_secret_key,
            )
            self._client = CosS3Client(config)
        return self._client

    def _generate_key(self, filename: str) -> str:
        """
        Generate a unique COS object key.

        Args:
            filename: Original filename

        Returns:
            COS object key with date-based path
        """
        now = datetime.now()
        # Use date-based folder structure
        date_path = now.strftime("%Y/%m/%d")
        # Get just the filename without path
        base_name = os.path.basename(filename)
        return f"videos/{date_path}/{base_name}"

    def upload(self, file_path: str) -> str:
        """
        Upload a file to COS.

        Args:
            file_path: Local file path

        Returns:
            Public URL of the uploaded file
        """
        key = self._generate_key(file_path)

        # Upload file
        self.client.upload_file(
            Bucket=settings.cos_bucket,
            Key=key,
            LocalFilePath=file_path,
            EnableMD5=True,
        )

        # Generate public URL
        url = f"https://{settings.cos_bucket}.cos.{settings.cos_region}.myqcloud.com/{key}"
        return url

    def delete(self, key: str) -> None:
        """
        Delete a file from COS.

        Args:
            key: COS object key
        """
        self.client.delete_object(
            Bucket=settings.cos_bucket,
            Key=key,
        )


# Singleton instance
storage_service = StorageService()
