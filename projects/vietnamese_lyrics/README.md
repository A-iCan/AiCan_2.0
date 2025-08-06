# Vietnamese Lyrics Processing System

Specialized system for Vietnamese language processing and lyrics management.

## Features

- **Lyrics Database**: Comprehensive Vietnamese lyrics storage
- **Language Processing**: Vietnamese-specific text analysis
- **Cultural Context**: Understanding of Vietnamese cultural references
- **Tone Processing**: Handling Vietnamese tonal system
- **Karaoke Integration**: Seamless integration with karaoke system

## Components

- `vietnamese_lyrics_api.py` - RESTful API for lyrics access
- `vietnamese_lyrics_database.py` - Database management

## Quick Start

```bash
# Initialize database
python vietnamese_lyrics_database.py init

# Start API server
python vietnamese_lyrics_api.py

# Test API
curl http://localhost:5000/api/lyrics/search?q=test
```

## Database Schema

- Songs table with metadata
- Lyrics table with text and timing
- Artists and albums
- Cultural context annotations

## Integration

- Used by karaoke system for Vietnamese songs
- Provides language processing for other systems
- Supports real-time lyrics synchronization