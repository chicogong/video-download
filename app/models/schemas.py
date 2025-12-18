"""Pydantic models for API requests and responses."""

from pydantic import BaseModel, HttpUrl


class VideoInfoRequest(BaseModel):
    """Request model for video info endpoint."""

    url: HttpUrl


class VideoFormat(BaseModel):
    """Video format information."""

    format_id: str
    ext: str
    resolution: str | None = None
    filesize: int | None = None
    filesize_approx: int | None = None
    vcodec: str | None = None
    acodec: str | None = None
    format_note: str | None = None


class VideoInfoResponse(BaseModel):
    """Response model for video info endpoint."""

    title: str
    duration: float | None = None
    thumbnail: str | None = None
    description: str | None = None
    uploader: str | None = None
    formats: list[VideoFormat] = []
    platform: str


class DownloadRequest(BaseModel):
    """Request model for download endpoint."""

    url: HttpUrl
    format_id: str | None = None  # If not specified, use best quality
    convert_to: str | None = None  # e.g., "mp4", "mp3"


class DownloadResponse(BaseModel):
    """Response model for download endpoint."""

    success: bool
    title: str
    cos_url: str
    file_size: int
    duration: float | None = None
    format: str


class ErrorResponse(BaseModel):
    """Error response model."""

    detail: str
    error_code: str | None = None


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    version: str
