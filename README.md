# Video Download API

A RESTful API for downloading videos from Bilibili, YouTube, TikTok and 1000+ other platforms, with automatic upload to Tencent Cloud COS.

## Features

- Download videos from multiple platforms (Bilibili, YouTube, TikTok, etc.)
- Get video information (title, duration, available formats)
- Select video quality
- Convert to different formats (MP4, MP3, etc.)
- Automatic upload to Tencent Cloud COS

## Supported Platforms

| Platform | Status | Notes |
|----------|--------|-------|
| Bilibili | Tested | Works without login for most videos |
| YouTube | Tested | Works without login |
| TikTok | Tested | Works without login |
| Douyin | Requires cookies | Need to provide browser cookies |

> Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp), supports 1000+ sites

## Quick Start

### Prerequisites

- Docker and Docker Compose (for Docker deployment)
- OR Python 3.12+ and FFmpeg (for local development)
- Tencent Cloud COS bucket and credentials

### Option 1: Docker Deployment

1. Clone the repository:
```bash
git clone https://github.com/chicogong/video-download.git
cd video-download
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Edit `.env` with your Tencent Cloud COS credentials:
```bash
COS_SECRET_ID=your_secret_id_here
COS_SECRET_KEY=your_secret_key_here
COS_REGION=ap-guangzhou
COS_BUCKET=your-bucket-name
```

4. Start the service:
```bash
docker-compose up -d
```

5. Access the API documentation:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Option 2: Local Development

1. Install Python 3.12+ and FFmpeg:
```bash
# macOS
brew install python@3.12 ffmpeg

# Ubuntu/Debian
sudo apt install python3.12 python3.12-venv ffmpeg
```

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create and configure `.env`:
```bash
cp .env.example .env
# Edit .env with your COS credentials
```

5. Run the server:
```bash
uvicorn app.main:app --reload
```

## API Endpoints

### Health Check
```
GET /api/v1/health
```

### Get Video Info
```bash
curl -X POST http://localhost:8000/api/v1/info \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.bilibili.com/video/BV1GJ411x7h7"}'
```

Response:
```json
{
  "title": "【官方 MV】Never Gonna Give You Up - Rick Astley",
  "duration": 212.393,
  "thumbnail": "http://...",
  "uploader": "索尼音乐中国",
  "formats": [
    {
      "format_id": "30080",
      "ext": "mp4",
      "resolution": "1920x1080",
      "filesize": 69809437,
      "vcodec": "avc1.640032",
      "acodec": "none"
    }
  ],
  "platform": "bilibili"
}
```

### Download Video
```bash
curl -X POST http://localhost:8000/api/v1/download \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.bilibili.com/video/BV1GJ411x7h7",
    "format_id": "30080",
    "convert_to": "mp4"
  }'
```

Response:
```json
{
  "success": true,
  "title": "【官方 MV】Never Gonna Give You Up - Rick Astley",
  "cos_url": "https://bucket.cos.ap-guangzhou.myqcloud.com/videos/2024/12/18/video.mp4",
  "file_size": 69809437,
  "duration": 212.393,
  "format": "mp4"
}
```

## Configuration

| Environment Variable | Description | Default |
|---------------------|-------------|---------|
| `COS_SECRET_ID` | Tencent Cloud Secret ID | (required) |
| `COS_SECRET_KEY` | Tencent Cloud Secret Key | (required) |
| `COS_REGION` | COS region | `ap-guangzhou` |
| `COS_BUCKET` | COS bucket name | (required) |
| `DOWNLOAD_DIR` | Temporary download directory | `/tmp/downloads` |
| `MAX_FILE_SIZE_MB` | Maximum file size in MB | `2048` |
| `DEBUG` | Enable debug mode | `false` |

## Project Structure

```
video-download/
├── app/
│   ├── main.py              # FastAPI application entry
│   ├── config.py            # Configuration management
│   ├── api/
│   │   └── routes.py        # API routes
│   ├── services/
│   │   ├── downloader.py    # yt-dlp download service
│   │   └── storage.py       # Tencent COS storage service
│   └── models/
│       └── schemas.py       # Pydantic models
├── deploy.sh                # SCF deployment script
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .env.deploy.example
└── README.md
```

## Deploy to Tencent Cloud SCF

### Prerequisites

1. Install [tccli](https://cloud.tencent.com/document/product/440/6176) (Tencent Cloud CLI)
2. Configure tccli with your credentials
3. Have a Tencent Cloud Container Registry namespace

### Deployment Steps

1. Create deployment config:
```bash
cp .env.deploy.example .env.deploy
```

2. Edit `.env.deploy`:
```bash
NAMESPACE=your-tcr-namespace
USERNAME=your-tcr-username
PASSWORD=your-tcr-password
FUNCTION_NAME=video-download-api
SCF_REGION=ap-beijing
```

3. Create `.env` with COS credentials (will be set as function env vars):
```bash
cp .env.example .env
# Edit .env with your COS credentials
```

4. Run deployment:
```bash
chmod +x deploy.sh
./deploy.sh
```

The script will:
- Build Docker image for linux/amd64
- Push to Tencent Container Registry
- Create/Update SCF function
- Create API Gateway trigger

## Notes

### Platform-specific Requirements

**Douyin (抖音)**
Douyin requires fresh cookies to download videos. You can:
1. Export cookies from your browser using a browser extension
2. Save cookies to a file and mount it in Docker
3. Use TikTok (international version) which works without cookies

**Bilibili Premium Content**
Some Bilibili videos (1080P 高码率) require a premium membership. You can:
1. Use `--cookies-from-browser` option with yt-dlp directly
2. Export cookies and configure in the application

### Format Conversion

The API supports converting videos to different formats:
- `mp4` - Standard video format
- `mp3` - Audio only extraction
- Other formats supported by FFmpeg

## License

MIT
