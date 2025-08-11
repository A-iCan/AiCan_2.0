# Professional Podcast Production Workflow

This document describes the complete professional podcast production workflow implemented for Episode 1, following industry standards for podcast distribution across Apple Podcasts, Spotify, and YouTube.

## Overview

The workflow implements the requirements specified in the problem statement:
- **Audio Production**: ElevenLabs TTS with Host A/B voices, professional normalization
- **Audio Standards**: -16 LUFS (stereo), true peak ≤ -1 dBTP, 8:00 target runtime
- **Metadata**: Proper iTunes podcast namespace, show/episode descriptions, categories
- **Cover Art**: 3000×3000 px JPEG/PNG meeting platform requirements
- **RSS Feed**: Production-ready RSS with iTunes tags for platform submission
- **Platform Submission**: Apple Podcasts Connect, Spotify for Podcasters, YouTube Studio workflows

## Quick Start

### 1. Episode 1 Production

```bash
# Set ElevenLabs API key (optional, fallback to placeholder audio)
export ELEVENLABS_API_KEY="your_api_key_here"

# Run complete Episode 1 production pipeline
cd /home/runner/work/AiCan_2.0/AiCan_2.0
PYTHONPATH=. python3 scripts/episode_1_production.py \
  --topic "AI and healthcare" \
  --output-dir ./episode_1_output
```

### 2. Platform Submission

```bash
# Validate RSS feed and generate submission guides
PYTHONPATH=. python3 scripts/platform_submission_helper.py \
  --rss-url "https://aican.ai/podcast/feed.xml" \
  --email "podcast@aican.ai" \
  --output submission_guide.json
```

## Architecture

### Core Components

1. **PodcastProductionAgent** (`aican/agents/podcast_production_agent.py`)
   - Content generation with topic analysis and script writing
   - Episode planning with segments and duration targeting
   - Show notes and citation management

2. **ElevenLabs TTS Integration** (`aican/communication/elevenlabs_tts.py`)
   - Professional Host A/B voice synthesis
   - Configurable voice settings and models
   - Fallback to placeholder audio if API unavailable

3. **Professional Audio Processing** (`aican/communication/podcast_audio_pro.py`)
   - FFmpeg-based audio normalization to -16 LUFS
   - True peak limiting to -1 dBTP
   - Segment combination with crossfading
   - MP3 encoding with optimal bitrates

4. **Enhanced RSS Feed Builder** (`aican/communication/podcast_feed.py`)
   - iTunes podcast namespace support
   - Professional metadata (categories, explicit flags, episode numbers)
   - Cover art integration and validation
   - JSON Feed format support

5. **Episode 1 Production Script** (`scripts/episode_1_production.py`)
   - Complete end-to-end production pipeline
   - Platform compliance verification
   - Submission checklist generation

6. **Platform Submission Helper** (`scripts/platform_submission_helper.py`)
   - RSS feed validation
   - Platform-specific submission guides
   - Apple Podcasts testing utilities

### Audio Processing Pipeline

```
Raw Audio Segments → Combination → Normalization → Encoding → Final MP3
                       ↓              ↓              ↓          ↓
                   Crossfading    -16 LUFS       128-192k    Ready for
                   Timing         -1 dBTP        CBR/VBR     Distribution
```

### Feed Generation Pipeline

```
Episode Content → Metadata Extraction → RSS Generation → iTunes Tags → Platform Ready
      ↓                    ↓                 ↓              ↓              ↓
  Script/Notes        Title/Description    XML Structure   Categories    Apple/Spotify/YouTube
  Audio Files         Duration/Size        Enclosures      Explicit      Submission Ready
  Cover Art           Publication Date     Images          Episode #
```

## Production Standards

### Audio Requirements

- **LUFS**: -16 LUFS for stereo content (industry standard)
- **Peak Limiting**: -1 dBTP true peak maximum
- **Duration**: Target 8:00 (480 seconds) with ±30 second tolerance
- **Format**: MP3 128-192 kbps CBR or high-quality VBR
- **Sample Rate**: 44.1 kHz (CD quality)

### Cover Art Requirements

- **Dimensions**: 3000×3000 pixels (Apple recommended)
- **Format**: JPEG or PNG
- **Color Space**: RGB
- **File Size**: Under 10MB
- **Aspect Ratio**: 1:1 (square)
- **Legibility**: Clear at small sizes (160×160px)

### RSS Feed Requirements

- **iTunes Namespace**: Complete iTunes podcast tags
- **Episode Metadata**: Numbers, seasons, duration, type
- **Enclosures**: Valid audio file URLs with correct MIME types
- **Categories**: Appropriate category/subcategory classification
- **Descriptions**: Show and episode descriptions under 4000 characters
- **Email**: Valid email for platform verification

## Platform Submission Workflow

### 1. Apple Podcasts Connect

**Timeline**: 1-7 days (new shows may take longer)

**Process**:
1. Test RSS feed in Apple Podcasts app using "Add a Show by URL..."
2. Verify artwork, audio playback, and metadata display
3. Submit to [Podcasts Connect](https://podcastsconnect.apple.com)
4. Add show by RSS URL
5. Configure availability, categories, and territories
6. Submit for review

**Requirements**:
- Valid RSS with iTunes tags
- Cover art 1400×1400px minimum (3000×3000px recommended)
- At least one episode with audio enclosure
- Show and episode descriptions

### 2. Spotify for Podcasters

**Timeline**: Immediate after email verification

**Process**:
1. Go to [Spotify for Podcasters](https://podcasters.spotify.com)
2. Choose "Claim your podcast" → "I have an RSS feed"
3. Enter RSS URL and verify details
4. Check email for 8-digit verification code
5. Enter code to complete claim
6. Configure settings and publish

**Requirements**:
- RSS feed with `<managingEditor>` or `<itunes:email>` tag
- Cover artwork minimum 1400×1400px
- At least one episode with audio
- Valid email for verification code

### 3. YouTube Studio

**Timeline**: 1-2 business days

**Process**:
1. Ensure YouTube channel has Advanced Features enabled
2. Go to [YouTube Studio](https://studio.youtube.com)
3. Create → New podcast → Submit RSS feed
4. Enter RSS URL and review imported details
5. Submit for review
6. Once approved, manage from Podcasts tab

**Requirements**:
- Verified YouTube channel with Advanced Features
- Valid RSS feed with audio enclosures
- Cover art becomes video thumbnails
- Content suitable for YouTube Community Guidelines

## File Structure

```
episode_1_output/
├── audio/                          # Raw audio segments
│   ├── episode_1_host_a.mp3       # Host A audio (ElevenLabs or placeholder)
│   └── episode_1_host_b.mp3       # Host B audio (ElevenLabs or placeholder)
├── masters/                        # Processed audio
│   └── episode_1_final.mp3        # Final production-ready MP3
├── cover_art.png                   # 3000×3000px cover artwork
├── feed/                           # RSS/JSON feeds
│   ├── feed.xml                    # Production RSS feed
│   └── feed.json                   # JSON Feed format
└── platform_submission/            # Submission materials
    └── submission_checklist.md     # Platform submission checklist
```

## Environment Configuration

### Required Environment Variables

```bash
# Optional: ElevenLabs API for professional TTS
export ELEVENLABS_API_KEY="your_elevenlabs_api_key"

# Python path for script execution
export PYTHONPATH="/home/runner/work/AiCan_2.0/AiCan_2.0"
```

### Dependencies

```bash
# Core dependencies (already in requirements.txt)
pip install pydantic httpx structlog openai

# Additional for podcast production
pip install Pillow requests  # Image processing and HTTP
```

### System Requirements

- **FFmpeg**: Required for audio processing with loudnorm filter
- **Python 3.12+**: Core runtime
- **Internet**: For ElevenLabs API (optional) and platform submission

## Usage Examples

### Basic Episode Production

```python
from scripts.episode_1_production import Episode1Producer

producer = Episode1Producer("my_episode_output")
results = producer.produce_episode_1("AI in radiology")

print(f"Success: {results['success']}")
print(f"Final audio: {results.get('final_file')}")
print(f"RSS feed: {results['feed_files']['rss_path']}")
```

### RSS Feed Validation

```python
from scripts.platform_submission_helper import PlatformSubmissionHelper

helper = PlatformSubmissionHelper()
validation = helper.validate_rss_feed("https://aican.ai/podcast/feed.xml")

print(f"Valid: {validation['valid']}")
print(f"Episodes: {validation['episode_count']}")
print(f"Errors: {validation.get('errors', [])}")
```

### Cover Art Generation

```python
from aican.communication.podcast_feed import generate_cover_art_template

result = generate_cover_art_template(
    "AI Daily",
    "Healthcare AI Updates", 
    "cover_art.png",
    size=3000
)

print(f"Generated: {result['success']}")
print(f"Valid: {result['validation']['valid']}")
```

## Testing and Quality Assurance

### Audio Quality Verification

```bash
# Analyze final audio compliance
ffmpeg -i episode_1_final.mp3 -af loudnorm=print_format=json -f null -

# Check duration
ffprobe -i episode_1_final.mp3 -show_entries format=duration -v quiet -of csv="p=0"
```

### RSS Feed Testing

```bash
# Validate RSS syntax
xmllint --valid feed.xml

# Test in Apple Podcasts app
# Open: podcasts://aican.ai/podcast/feed.xml
```

### Cover Art Validation

```python
from aican.communication.podcast_feed import validate_cover_art

validation = validate_cover_art("cover_art.png")
print(f"Valid: {validation['valid']}")
print(f"Size: {validation['width']}×{validation['height']}")
print(f"Recommendations: {validation.get('recommendations', [])}")
```

## Troubleshooting

### Common Issues

1. **FFmpeg loudnorm not found**
   ```bash
   # Verify ffmpeg installation
   ffmpeg -filters | grep loudnorm
   
   # Ubuntu/Debian: Install full ffmpeg
   sudo apt-get install ffmpeg
   ```

2. **ElevenLabs API failures**
   - Check API key validity
   - Verify account credit balance
   - Script automatically falls back to placeholder audio

3. **RSS validation errors**
   - Ensure proper XML encoding (UTF-8)
   - Validate iTunes namespace tags
   - Check audio file URLs are accessible

4. **Cover art rejection**
   - Verify 3000×3000px dimensions
   - Use RGB color space
   - Keep file size under 10MB

### Performance Optimization

- **Audio Processing**: Use SSD storage for faster FFmpeg operations
- **TTS Generation**: Cache generated audio for repeated use
- **RSS Generation**: Pre-validate XML structure before writing

## Production Deployment

### CDN Setup

1. Upload final audio files to CDN (AWS CloudFront, etc.)
2. Update RSS feed enclosure URLs to CDN paths
3. Upload cover art to CDN
4. Update RSS feed image URLs

### Monitoring

- **RSS Feed**: Monitor feed accessibility and validity
- **Audio Files**: Verify CDN delivery and streaming performance
- **Platform Status**: Check Apple/Spotify/YouTube podcast dashboards

### Automation

The production scripts can be integrated into CI/CD pipelines:

```yaml
# GitHub Actions example
- name: Produce Episode
  run: |
    PYTHONPATH=. python3 scripts/episode_1_production.py \
      --topic "${{ inputs.topic }}" \
      --output-dir ./episode_output
    
- name: Upload to CDN
  run: |
    aws s3 sync ./episode_output/masters/ s3://podcast-cdn/audio/
    aws s3 sync ./episode_output/cover_art.png s3://podcast-cdn/images/
```

## Compliance and Standards

This implementation follows:

- **RSS 2.0 Specification**: Complete RSS compatibility
- **iTunes Podcast Specification**: Full iTunes namespace support  
- **EBU R128 Loudness Standard**: -16 LUFS normalization
- **Apple Podcasts Guidelines**: Cover art and content requirements
- **Spotify Podcast Guidelines**: Technical and content standards
- **YouTube Podcast Policies**: Community guidelines compliance

The workflow produces production-ready content that meets all major podcast platform requirements for professional distribution.