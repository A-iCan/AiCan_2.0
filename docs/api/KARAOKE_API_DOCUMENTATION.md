# Vietnamese Karaoke System API Documentation

## Overview

The Vietnamese Karaoke System provides a comprehensive API for processing YouTube videos into karaoke format with specialized support for Vietnamese language content. All API operations follow the Tu Agent approval chain: Claude Code → Tu Agent → User.

## Base URL

```
Production: https://api.karaoke.aican.app
Development: http://localhost:3000
```

## Authentication

All API requests require authentication via API key:

```bash
Authorization: Bearer YOUR_API_KEY
```

API keys are issued with Tu Agent approval only.

## Endpoints

### 1. Process YouTube Video

Convert a YouTube video into karaoke format with vocal separation and lyrics synchronization.

```http
POST /api/karaoke/process
```

#### Request Body

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "options": {
    "quality": "high",
    "vocal_removal": true,
    "lyrics_sync": true,
    "output_format": "mp4"
  }
}
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| url | string | Yes | YouTube video URL |
| options.quality | string | No | Output quality: "low", "medium", "high" (default: "high") |
| options.vocal_removal | boolean | No | Enable vocal separation (default: true) |
| options.lyrics_sync | boolean | No | Enable lyrics synchronization (default: true) |
| options.output_format | string | No | Output format: "mp4", "webm" (default: "mp4") |

#### Response

```json
{
  "request_id": "req_abc123",
  "status": "processing",
  "video_info": {
    "title": "Đến Với Nhau",
    "artist": "Vũ",
    "duration": 273,
    "is_vietnamese": true
  },
  "processing_steps": [
    {
      "step": "download",
      "status": "completed",
      "progress": 100
    },
    {
      "step": "vocal_separation",
      "status": "in_progress",
      "progress": 45
    }
  ],
  "estimated_completion": "2024-01-03T10:15:30Z"
}
```

#### Tu Agent Approval

- **Auto-approved**: Videos under 10 minutes, standard quality
- **Requires approval**: Videos over 10 minutes, high-quality processing, batch requests

### 2. Get Processing Status

Check the status of a karaoke processing request.

```http
GET /api/karaoke/status/{request_id}
```

#### Response

```json
{
  "request_id": "req_abc123",
  "status": "completed",
  "progress": 100,
  "result": {
    "karaoke_url": "https://cdn.aican.app/karaoke/req_abc123.mp4",
    "instrumental_url": "https://cdn.aican.app/audio/req_abc123_instrumental.mp3",
    "lyrics": {
      "format": "srt",
      "url": "https://cdn.aican.app/lyrics/req_abc123.srt",
      "language": "vi",
      "accuracy": 0.98
    }
  },
  "processing_time": 125.3,
  "tu_agent_approval": {
    "approved": true,
    "approval_id": "TU-2024-0103-001"
  }
}
```

### 3. Vietnamese Lyrics Database

Access the Vietnamese lyrics database with tone-corrected lyrics.

```http
GET /api/karaoke/lyrics
```

#### Query Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| search | string | Search query for song title or artist |
| artist | string | Filter by artist name |
| limit | integer | Maximum results (default: 20, max: 100) |
| offset | integer | Pagination offset |

#### Response

```json
{
  "results": [
    {
      "song_id": "vn_001",
      "title": "Đến Với Nhau",
      "artist": "Vũ",
      "lyrics": [
        {
          "line": 1,
          "start_time": 15.0,
          "end_time": 18.5,
          "text": "Đến với nhau bằng cả trái tim",
          "tone_corrected": true
        }
      ],
      "metadata": {
        "genre": "Pop",
        "year": 2023,
        "verified": true
      }
    }
  ],
  "total": 156,
  "limit": 20,
  "offset": 0
}
```

### 4. Health Check

Check service health and availability.

```http
GET /api/karaoke/health
```

#### Response

```json
{
  "status": "healthy",
  "version": "2.0.0",
  "services": {
    "youtube_api": "operational",
    "vocal_processor": "operational",
    "lyrics_db": "operational",
    "tu_agent": "connected"
  },
  "uptime": 864000,
  "last_check": "2024-01-03T10:00:00Z"
}
```

### 5. Create Karaoke Session (WebSocket)

Real-time karaoke session with synchronized lyrics display.

```javascript
const ws = new WebSocket('wss://api.karaoke.aican.app/ws/session');

// Send request
ws.send(JSON.stringify({
  action: 'start_session',
  video_id: 'req_abc123'
}));

// Receive updates
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'lyrics_update') {
    console.log(`Current line: ${data.current_line.text}`);
  }
};
```

## Rate Limiting

| Tier | Requests/Minute | Concurrent Processing | Tu Agent Override |
|------|-----------------|----------------------|-------------------|
| Free | 10 | 1 | No |
| Basic | 60 | 3 | No |
| Premium | 300 | 10 | Yes |
| Enterprise | Unlimited | Unlimited | Yes |

## Error Codes

| Code | Description | Resolution |
|------|-------------|------------|
| 400 | Invalid request | Check request parameters |
| 401 | Unauthorized | Verify API key |
| 403 | Tu Agent denied | Request requires Tu Agent approval |
| 404 | Not found | Check resource ID |
| 429 | Rate limit exceeded | Wait or upgrade tier |
| 500 | Server error | Contact support |
| 503 | Service unavailable | Try again later |

## Example Implementation

### Python

```python
import requests

API_KEY = "your_api_key"
BASE_URL = "https://api.karaoke.aican.app"

def process_youtube_video(youtube_url):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "url": youtube_url,
        "options": {
            "quality": "high",
            "vocal_removal": True,
            "lyrics_sync": True
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/api/karaoke/process",
        json=payload,
        headers=headers
    )
    
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Error: {response.status_code} - {response.text}")

# Usage
result = process_youtube_video("https://www.youtube.com/watch?v=e5Td3zrVdX4")
print(f"Processing request: {result['request_id']}")
```

### JavaScript

```javascript
const API_KEY = 'your_api_key';
const BASE_URL = 'https://api.karaoke.aican.app';

async function processYouTubeVideo(youtubeUrl) {
  const response = await fetch(`${BASE_URL}/api/karaoke/process`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${API_KEY}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      url: youtubeUrl,
      options: {
        quality: 'high',
        vocal_removal: true,
        lyrics_sync: true
      }
    })
  });
  
  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }
  
  return await response.json();
}

// Usage
processYouTubeVideo('https://www.youtube.com/watch?v=e5Td3zrVdX4')
  .then(result => console.log(`Processing request: ${result.request_id}`))
  .catch(error => console.error('Error:', error));
```

## Webhooks

Configure webhooks to receive processing updates:

```json
{
  "webhook_url": "https://your-server.com/webhook",
  "events": ["processing.started", "processing.completed", "processing.failed"],
  "secret": "your_webhook_secret"
}
```

Webhook payload:

```json
{
  "event": "processing.completed",
  "request_id": "req_abc123",
  "timestamp": "2024-01-03T10:15:30Z",
  "data": {
    "karaoke_url": "https://cdn.aican.app/karaoke/req_abc123.mp4",
    "processing_time": 125.3
  },
  "signature": "sha256=abc123..."
}
```

## Support

- **Documentation**: https://docs.aican.app/karaoke
- **Tu Agent Dashboard**: https://tu.aican.app
- **Support Email**: support@aican.app (requires Tu Agent approval for technical issues)
- **Status Page**: https://status.aican.app

## Version History

- **v2.0.0** (2024-01-03): Tu Agent integration, Vietnamese lyrics database
- **v1.5.0** (2023-12-15): WebSocket support, real-time lyrics
- **v1.0.0** (2023-11-01): Initial release

---

*All API operations are monitored by Tu Agent. Abuse will result in immediate suspension.*