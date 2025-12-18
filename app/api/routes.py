"""API routes for video download service."""

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import (
    DownloadRequest,
    DownloadResponse,
    ErrorResponse,
    HealthResponse,
    VideoInfoRequest,
    VideoInfoResponse,
)
from app.services.downloader import downloader_service
from app.services.storage import storage_service

router = APIRouter(prefix="/api/v1", tags=["video"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
)
async def health_check() -> HealthResponse:
    """Check if the service is healthy."""
    return HealthResponse(
        status="healthy",
        version=settings.api_version,
    )


@router.post(
    "/info",
    response_model=VideoInfoResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Get video information",
    description="Retrieve video metadata including available formats without downloading.",
)
async def get_video_info(request: VideoInfoRequest) -> VideoInfoResponse:
    """
    Get video information from URL.

    Returns video metadata including:
    - Title, duration, thumbnail
    - Uploader information
    - Available formats with quality options
    """
    try:
        info = downloader_service.get_video_info(str(request.url))
        return info
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to get video info: {str(e)}",
        )


@router.post(
    "/download",
    response_model=DownloadResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Download video and upload to COS",
    description="Download video from URL, optionally convert format, and upload to Tencent Cloud COS.",
)
async def download_video(request: DownloadRequest) -> DownloadResponse:
    """
    Download a video and upload to COS.

    Steps:
    1. Download video using yt-dlp
    2. Convert format if requested (e.g., to mp3)
    3. Upload to Tencent Cloud COS
    4. Return COS URL

    Parameters:
    - url: Video URL (supports Bilibili, YouTube, Douyin, etc.)
    - format_id: Specific format ID from /info endpoint (optional)
    - convert_to: Convert to format after download, e.g., "mp4", "mp3" (optional)
    """
    file_path = None
    try:
        # Download video
        result = downloader_service.download(
            url=str(request.url),
            format_id=request.format_id,
            convert_to=request.convert_to,
        )
        file_path = result["file_path"]

        # Upload to COS
        cos_url = storage_service.upload(file_path)

        return DownloadResponse(
            success=True,
            title=result["title"],
            cos_url=cos_url,
            file_size=result["file_size"],
            duration=result["duration"],
            format=result["format"],
        )

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Download failed: {str(e)}",
        )

    finally:
        # Cleanup local file
        if file_path:
            downloader_service.cleanup(file_path)
