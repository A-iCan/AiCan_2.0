# AiKara Enhanced Karaoke System - Test Guide 🎤

## Quick Test Instructions

### 1. Open the Web App
Visit: https://aikara-web-edxyr35eg-theanhbach-6594s-projects.vercel.app

### 2. Test with Vietnamese Songs
Try these popular Vietnamese songs:

1. **"Sóng Gió" by Jack**
   - URL: `https://www.youtube.com/watch?v=Llw9Q6akRo4`
   - Modern Vietnamese ballad

2. **"Như Ngày Hôm Qua" by Sơn Tùng M-TP**
   - URL: `https://www.youtube.com/watch?v=xypzmu5mMPY`
   - Popular Vietnamese pop song

3. **"Em Của Ngày Hôm Qua" (acoustic/cover versions)**
   - Search YouTube for copyright-free versions

### 3. How to Test

1. **Paste URL**: Copy one of the YouTube URLs above
2. **Click "Create Karaoke"**: The system will start processing
3. **Wait for Processing**: This may take 30-60 seconds
4. **Check Results**: You should see:
   - 🎵 Audio player with vocals removed
   - 📝 Synchronized Vietnamese lyrics
   - 🎯 Multiple highlight modes (Line/Word/Syllable/Karaoke)
   - 📊 Quality metrics display

### 4. What to Look For

#### Audio Quality
- Vocals should be significantly reduced (-20dB or more)
- Background music should remain clear
- No major artifacts or distortion

#### Lyrics Synchronization
- Vietnamese text should display correctly (no encoding issues)
- Lyrics should highlight in sync with the music
- Smooth transitions between lines

#### Quality Metrics
- **SDR**: Should be ≥ 9.0 dB (vocal separation quality)
- **SNR**: Should be ≥ 20.0 dB (signal quality)
- **Vocal Suppression**: Should be ≤ -20.0 dB
- **Frequency Correlation**: Should be ≥ 0.8

### 5. Test Different Features

1. **Highlight Modes**: Try switching between:
   - Line mode (entire line highlights)
   - Word mode (word-by-word)
   - Syllable mode (syllable-level precision)
   - Karaoke mode (progressive fill)

2. **Playback Controls**:
   - Play/Pause
   - Tempo adjustment (0.5x - 1.5x)
   - Pitch shift (-6 to +6 semitones)

3. **File Upload**: Try uploading a local MP3/MP4 file

### 6. Current Limitations

⚠️ **Note**: The current deployment uses simulated processing for demo purposes. Full processing requires:
- Demucs v4 model deployment
- YouTube API integration
- Vietnamese lyrics database connection

### 7. Troubleshooting

| Issue | Solution |
|-------|----------|
| "Processing failed" | Try a different video or shorter clip |
| No lyrics displayed | Video may not have captions available |
| Poor vocal removal | Source may have unusual mixing |
| Slow processing | Normal for high-quality mode (up to 60s) |

### 8. API Testing

For developers, test the API directly:

```bash
# Test enhanced processing endpoint
curl -X POST https://aikara-web-edxyr35eg.vercel.app/api/process-enhanced \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=Llw9Q6akRo4",
    "quality": "excellent",
    "language": "vi"
  }'
```

## Expected Demo Experience

Since the backend processing is simulated in the current deployment:
1. You'll see the UI and all controls
2. Sample lyrics will be displayed
3. Quality metrics will show target values
4. Audio playback will work with the original file

## Full System Requirements

For complete functionality, deploy with:
- Python 3.8+ with Demucs v4
- GPU support for faster processing
- YouTube-dl or yt-dlp
- Vietnamese NLP libraries
- 8GB+ RAM for processing

---
🎤 Happy Testing! Report issues at: https://github.com/teano-uTTu-9788/AiCan_2.0/issues
