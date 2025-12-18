"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings

app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="""
## Video Download API

A RESTful API for downloading videos from various platforms and uploading to Tencent Cloud COS.

### Supported Platforms
- **Bilibili** - Chinese video platform
- **YouTube** - Global video platform
- **Douyin/TikTok** - Short video platform
- And 1000+ more sites supported by yt-dlp

### Features
- Get video information (title, duration, available formats)
- Download videos with quality selection
- Convert to different formats (MP4, MP3, etc.)
- Automatic upload to Tencent Cloud COS
""",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Disabled because allow_origins is wildcard
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to docs."""
    return {
        "message": "Video Download API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
