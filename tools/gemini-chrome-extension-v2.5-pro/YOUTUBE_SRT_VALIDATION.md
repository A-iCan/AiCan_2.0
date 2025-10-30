# 🎬 YouTube SRT Validation Guide
**Gemini Storybook Extractor v2.5.1**

---

## **Objective**

Validate that generated SRT captions are YouTube-compatible and properly synced with audio.

---

## **Prerequisites**

1. ✅ Successful extraction from end-to-end test
2. ✅ `captions.srt` file available
3. ✅ YouTube account (for upload test)
4. ✅ ffmpeg installed (for video generation)

---

## **Phase 1: SRT Format Validation**

### **TEST 1: Syntax Validation**

**Objective:** Verify SRT format is correct

**Steps:**
```bash
# Check SRT file
cat test-output/captions.srt
```

**Success Criteria:**

Valid SRT format:
```
1
00:00:00,000 --> 00:00:04,200
First caption text

2
00:00:04,200 --> 00:00:08,500
Second caption text

3
00:00:08,500 --> 00:00:12,300
Third caption text
```

**Validation:**
- ✅ Sequential numbering (1, 2, 3, ...)
- ✅ Timing format: `HH:MM:SS,mmm --> HH:MM:SS,mmm`
- ✅ Blank line between entries
- ✅ No overlapping timestamps
- ✅ Captions have actual text (not empty)

**Validation Script:**
```bash
#!/bin/bash
# validate_srt.sh

SRT_FILE="$1"

# Check format
grep -E "^[0-9]+$" "$SRT_FILE" > /dev/null && echo "✅ Numbering OK" || echo "❌ Numbering FAIL"
grep -E "^[0-9]{2}:[0-9]{2}:[0-9]{2},[0-9]{3} --> [0-9]{2}:[0-9]{2}:[0-9]{2},[0-9]{3}$" "$SRT_FILE" > /dev/null && echo "✅ Timing OK" || echo "❌ Timing FAIL"

# Check for overlaps
python3 << 'EOF'
import sys
import re

def parse_time(time_str):
    h, m, s_ms = time_str.split(':')
    s, ms = s_ms.split(',')
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000

with open(sys.argv[1]) as f:
    lines = f.readlines()

times = []
for line in lines:
    match = re.match(r'(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})', line)
    if match:
        start = parse_time(match.group(1))
        end = parse_time(match.group(2))
        if times and start < times[-1][1]:
            print(f"❌ Overlap: {match.group(0)}")
            sys.exit(1)
        times.append((start, end))

print(f"✅ No overlaps ({len(times)} entries)")
EOF
```

---

### **TEST 2: Timing Accuracy**

**Objective:** Verify timing uses actual audio durations

**Steps:**
```bash
# Compare SRT timing to manifest audio durations
python3 << 'EOF'
import json
import re

# Load manifest
with open('test-output/manifest.json') as f:
    manifest = json.load(f)

# Load SRT
with open('test-output/captions.srt') as f:
    srt = f.read()

# Parse SRT timings
timings = re.findall(r'(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})', srt)

# Check if SRT uses actual audio durations
print("SRT Timing vs Manifest Audio Duration:")
for i, (start_h, start_m, start_s, start_ms, end_h, end_m, end_s, end_ms) in enumerate(timings):
    srt_duration = (int(end_h)*3600 + int(end_m)*60 + int(end_s) + int(end_ms)/1000) - \
                   (int(start_h)*3600 + int(start_m)*60 + int(start_s) + int(start_ms)/1000)
    
    manifest_duration = manifest['slides'][i]['audioDuration']
    
    diff = abs(srt_duration - manifest_duration)
    status = "✅" if diff < 0.5 else "⚠️"
    
    print(f"{status} Slide {i+1}: SRT={srt_duration:.1f}s, Manifest={manifest_duration:.1f}s, Diff={diff:.1f}s")

EOF
```

**Success Criteria:**
- ✅ Timing differences < 0.5s (±500ms)
- ✅ Target: Differences < 0.1s (±100ms)

---

## **Phase 2: Video Generation (MP4 + SRT)**

### **TEST 3: Generate Video with ffmpeg**

**Objective:** Create MP4 from images and audio for YouTube upload

**Steps:**

```bash
#!/bin/bash
# generate_video.sh

OUTPUT="test-output"

# Create video from images + audio
cd "$OUTPUT"

# Generate file list for ffmpeg
for i in {01..13}; do
  echo "file 'assets/image_$i.png'" >> images.txt
  echo "duration $(jq -r ".slides[$((i-1))].audioDuration" manifest.json)" >> images.txt
done

# Generate audio concat list
for i in {01..13}; do
  echo "file 'assets/audio_$i.ogg'" >> audio.txt
done

# Concatenate audio
ffmpeg -f concat -safe 0 -i audio.txt -c copy audio_combined.ogg

# Create video from images
ffmpeg -f concat -safe 0 -i images.txt -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" -r 1 video_silent.mp4

# Combine video + audio
ffmpeg -i video_silent.mp4 -i audio_combined.ogg -c:v copy -c:a aac output.mp4

echo "✅ Video generated: output.mp4"
```

**Success Criteria:**
- ✅ MP4 file created
- ✅ Duration matches total audio duration
- ✅ All images visible
- ✅ Audio synced

---

### **TEST 4: Verify SRT Sync with Video**

**Objective:** Check caption timing against video

**Steps:**

```bash
# Play video with captions in VLC or ffplay
ffplay -i output.mp4 -vf "subtitles=captions.srt"

# Manual validation:
# - Do captions appear at correct times?
# - Do captions match spoken audio?
# - Do captions disappear when audio ends?
```

**Success Criteria:**
- ✅ Captions appear when audio starts
- ✅ Captions disappear when audio ends
- ✅ No lag or early appearance (±100ms acceptable)

---

## **Phase 3: YouTube Upload Test**

### **TEST 5: Upload to YouTube (Private)**

**Objective:** Verify YouTube accepts SRT format

**Steps:**

1. **Upload Video:**
   - Go to YouTube Studio → Create → Upload video
   - Select `output.mp4`
   - Set to **Private** (test only)
   - Upload

2. **Add Captions:**
   - Go to Video → Subtitles
   - Add → Upload file → SubRip (.srt)
   - Select `captions.srt`
   - Upload

3. **Preview:**
   - Click video thumbnail
   - Enable captions (CC button)
   - Watch video

**Success Criteria:**
- ✅ YouTube accepts SRT upload (no format errors)
- ✅ Captions appear in video player
- ✅ Timing is correct
- ✅ Text is readable

---

### **TEST 6: YouTube Caption Quality Check**

**Objective:** Verify caption quality meets YouTube standards

**Checklist:**
- ✅ Captions are in correct language
- ✅ Text is accurate (matches audio/images)
- ✅ Timing is synced (±1s acceptable)
- ✅ No overlapping captions
- ✅ Readable font size (YouTube default)
- ✅ No cut-off text

---

## **Phase 4: Multi-Language Test (Optional)**

### **TEST 7: French Storybook**

**Objective:** Verify language detection works

**Test URL:** [French Gemini Storybook]

**Steps:**
1. Extract French storybook
2. Check manifest language field
3. Generate SRT
4. Verify French text extracted

**Success Criteria:**
- ✅ `manifest.language` = "fr"
- ✅ `slides[].captionLanguage` = "fr"
- ✅ French text in captions
- ✅ SRT contains French characters (é, à, ç, etc.)

---

## **Phase 5: Production Validation**

### **TEST 8: Full Pipeline (End-to-End)**

**Objective:** Validate complete workflow

**Steps:**
1. Extract Gemini Storybook
2. Generate video with ffmpeg
3. Upload to YouTube (private)
4. Verify monetization eligibility

**Success Criteria:**
- ✅ Complete extraction (no errors)
- ✅ Video generated successfully
- ✅ YouTube accepts upload
- ✅ Captions display correctly
- ✅ **Eligible for monetization** (no copyright issues)

---

## **Acceptance Criteria**

| Test | Critical | Pass Threshold |
|------|----------|----------------|
| SRT Format | ✅ P0 | 100% |
| Timing Accuracy | ✅ P1 | ±500ms |
| Video Generation | ✅ P1 | Successful |
| SRT Sync | ✅ P0 | ±100ms |
| YouTube Upload | ✅ P0 | Accepted |
| Caption Quality | ✅ P0 | Readable |
| Multi-Language | ⚠️ P2 | Optional |
| Full Pipeline | ✅ P0 | Complete |

**Overall Pass:** All P0 tests + 75% of P1 tests

---

## **Troubleshooting**

### **Issue: YouTube rejects SRT**
**Solution:** Check format with validator script

### **Issue: Captions out of sync**
**Solution:** Verify audio duration detection worked

### **Issue: No captions extracted**
**Solution:** Check TextExtractor module loaded

### **Issue: French text garbled**
**Solution:** Check UTF-8 encoding

---

## **Production Checklist**

Before declaring production-ready:

- [ ] All P0 tests passed
- [ ] YouTube accepts SRT format
- [ ] Captions synced within ±100ms
- [ ] Multi-language tested (2+ languages)
- [ ] Full pipeline validated
- [ ] Zero copyright issues
- [ ] Monetization eligible

---

**Status:** Ready for validation  
**Expected Duration:** 1-2 hours  
**Success Rate Target:** 100% (YouTube acceptance)

