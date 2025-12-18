"""Video download service using yt-dlp."""

import os
import uuid
from pathlib import Path
from typing import Any

import yt_dlp

from app.config import settings
from app.models.schemas import VideoFormat, VideoInfoResponse


class DownloaderService:
    """Service for downloading videos using yt-dlp."""

    def __init__(self):
        """Initialize the downloader service."""
        self.download_dir = Path(settings.download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def _get_platform(self, url: str) -> str:
        """Detect platform from URL."""
        url_lower = url.lower()
        if "bilibili.com" in url_lower or "b23.tv" in url_lower:
            return "bilibili"
        elif "youtube.com" in url_lower or "youtu.be" in url_lower:
            return "youtube"
        elif "douyin.com" in url_lower or "tiktok.com" in url_lower:
            return "douyin"
        else:
            return "unknown"

    def get_video_info(self, url: str) -> VideoInfoResponse:
        """
        Get video information without downloading.

        Args:
            url: Video URL

        Returns:
            VideoInfoResponse with video metadata
        """
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[arg-type]
            info = ydl.extract_info(url, download=False)

        if info is None:
            raise ValueError(f"Could not extract video information from URL: {url}")

        formats = []
        raw_formats = info.get("formats") or []
        for f in raw_formats:
            # Skip formats without video or audio
            if f.get("vcodec") == "none" and f.get("acodec") == "none":
                continue

            formats.append(
                VideoFormat(
                    format_id=f.get("format_id", ""),
                    ext=f.get("ext", ""),
                    resolution=f.get("resolution"),
                    filesize=f.get("filesize"),
                    filesize_approx=f.get("filesize_approx"),
                    vcodec=f.get("vcodec"),
                    acodec=f.get("acodec"),
                    format_note=f.get("format_note"),
                )
            )

        return VideoInfoResponse(
            title=info.get("title") or "Unknown",
            duration=info.get("duration"),
            thumbnail=info.get("thumbnail"),
            description=info.get("description"),
            uploader=info.get("uploader"),
            formats=formats,
            platform=self._get_platform(url),
        )

    def download(
        self,
        url: str,
        format_id: str | None = None,
        convert_to: str | None = None,
    ) -> dict[str, Any]:
        """
        Download a video.

        Args:
            url: Video URL
            format_id: Specific format ID to download (optional)
            convert_to: Convert to format after download (e.g., "mp4", "mp3")

        Returns:
            Dict with download result including file path and metadata
        """
        # Generate unique filename
        unique_id = str(uuid.uuid4())[:8]
        output_template = str(self.download_dir / f"%(title)s_{unique_id}.%(ext)s")

        ydl_opts: dict[str, Any] = {
            "outtmpl": output_template,
            "quiet": True,
            "no_warnings": True,
        }

        # Set format selection
        if format_id:
            ydl_opts["format"] = format_id
        else:
            # Default: best video + best audio, merged
            ydl_opts["format"] = "bestvideo+bestaudio/best"

        # Handle format conversion
        if convert_to:
            if convert_to.lower() == "mp3":
                ydl_opts["format"] = "bestaudio/best"
                ydl_opts["postprocessors"] = [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ]
            elif convert_to.lower() == "mp4":
                ydl_opts["postprocessors"] = [
                    {
                        "key": "FFmpegVideoConvertor",
                        "preferedformat": "mp4",
                    }
                ]
            else:
                # Generic conversion
                ydl_opts["postprocessors"] = [
                    {
                        "key": "FFmpegVideoConvertor",
                        "preferedformat": convert_to,
                    }
                ]

        # Merge to mp4 by default when downloading separate streams
        if not convert_to:
            ydl_opts["merge_output_format"] = "mp4"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[arg-type]
            info = ydl.extract_info(url, download=True)

        if info is None:
            raise ValueError(f"Could not download video from URL: {url}")

        # Find the downloaded file
        # yt-dlp may change the extension based on post-processing
        expected_ext = convert_to if convert_to else info.get("ext", "mp4")
        if convert_to and convert_to.lower() == "mp3":
            expected_ext = "mp3"

        # Get the actual filename from info
        filename = ydl.prepare_filename(info)

        # Handle post-processor filename changes
        if convert_to:
            base = os.path.splitext(filename)[0]
            filename = f"{base}.{expected_ext}"

        # Verify file exists, try alternatives if not
        if not os.path.exists(filename):
            # Try to find any file matching the pattern
            base = filename.rsplit(".", 1)[0]
            for ext in [expected_ext, "mp4", "webm", "mkv", "mp3", "m4a"]:
                alt_filename = f"{base}.{ext}"
                if os.path.exists(alt_filename):
                    filename = alt_filename
                    break

        # Verify file exists
        if not os.path.exists(filename):
            raise RuntimeError(f"Downloaded file not found: {filename}")

        file_size = os.path.getsize(filename)

        # Check file size limit
        max_bytes = settings.max_file_size_mb * 1024 * 1024
        if file_size > max_bytes:
            os.remove(filename)
            raise ValueError(
                f"File size ({file_size // 1024 // 1024}MB) exceeds maximum allowed ({settings.max_file_size_mb}MB)"
            )

        return {
            "title": info.get("title", "Unknown"),
            "duration": info.get("duration"),
            "file_path": filename,
            "file_size": file_size,
            "format": os.path.splitext(filename)[1][1:],  # Extension without dot
        }

    def cleanup(self, file_path: str) -> None:
        """
        Remove a downloaded file.

        Args:
            file_path: Path to the file to remove
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass  # Ignore cleanup errors


# Singleton instance
downloader_service = DownloaderService()
