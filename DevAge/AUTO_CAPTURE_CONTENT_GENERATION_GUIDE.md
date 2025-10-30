# Auto-Capture Extension - YouTube Content Generation Guide

**Assigned To**: CC1 (Claude Code Instance 1)
**Correlation ID**: `cc-delegate-auto-capture-content-gen-20251030T064600Z`
**Status**: ASSIGNED
**Priority**: P0 (after H2 deployment)
**Estimated Duration**: 2-3 hours

---

## Objective

Use the auto-capture Chrome extension to locally test Gemini storybook extraction and generate YouTube-ready video content.

**Workflow**:
```
Gemini Share URL → Auto-Capture Extension → Extract JSON →
OpenStoryManifest → Video Generation → YouTube Upload
```

---

## Phase 1: Setup Local Environment

### Prerequisites
- [ ] Chrome browser with auto-capture extension installed
- [ ] Local API key for Gemini (configured in extension)
- [ ] FFmpeg for video/audio processing
- [ ] YouTube API credentials (optional, for upload testing)
- [ ] H2 deployment live (after quota reset ~07:00 UTC)

### Extension Configuration
1. Load extension from: `/Users/nguythe/DevAge/chrome-extension/`
2. Configure API key in extension options
3. Set API endpoint: `http://localhost:8080/api/extract` (local) or `https://ai-can-read.vercel.app/api/extract` (deployed)
4. Enable logging for debugging

### Local Backend Setup
```bash
cd /Users/nguythe/aican-backend
npm install
npm run dev  # Start extraction service on localhost:8080
```

---

## Phase 2: Test Auto-Capture Extension

### Test Case 1: Basic Extraction
**URL**: Gemini storybook share link (e.g., `https://gemini.google.com/share/17aedd3a2d54`)

**Expected Output**:
```json
{
  "format": "OpenStoryManifest",
  "version": "1.0",
  "title": "Story Title",
  "slides": [
    {
      "title": "Slide 1",
      "content": "Story content",
      "imageUrl": "data:image/png;base64,...",
      "audioUrl": "data:audio/mp3;base64,...",
      "durationSec": 10
    }
  ]
}
```

**Testing Steps**:
1. Navigate to Gemini share URL in Chrome
2. Click extension icon
3. Select "Extract Storybook"
4. Monitor extension console for extraction progress
5. Verify manifest structure matches OpenStoryManifest schema
6. Check extraction saved to `/Users/nguythe/aican-backend/extractions/`

### Test Case 2: Multiple Stories
Generate 3+ different storybook shares to test:
- Consistency of extraction
- Different story lengths (2min, 5min, 10min)
- Various art styles and narration qualities

---

## Phase 3: Generate Video Content

### Convert Manifest to Video

**Tool**: FFmpeg with ImageMagick

```bash
# Generate single storybook video
node /Users/nguythe/DevAge/devtool-extractor/manifest-to-video.js \
  --manifest=/path/to/manifest.json \
  --output=/path/to/storybook.mp4 \
  --format=youtube \
  --quality=1080p

# Expected output: `/path/to/storybook.mp4` (5-10 MB)
```

### Video Assets to Create
- [ ] Main storybook video (1080p MP4)
- [ ] Thumbnail image (1280x720, PNG/JPG)
- [ ] Title card (3 seconds, with story title)
- [ ] End screen (5 seconds, with CTA)

### Audio Processing
```bash
# Extract audio from narration
ffmpeg -i extracted-audio.mp3 -c:a aac -b:a 128k output-audio.aac

# Mix with background music (optional)
ffmpeg -i storybook-video.mp4 -i bg-music.mp3 -filter_complex \
  "amix=inputs=2:duration=first:dropout_transition=2" output.mp4
```

---

## Phase 4: Test YouTube Upload Flow

### Create YouTube Test Video

**Metadata**:
```
Title: "AI-Generated Children's Story: [Story Name]"
Description: "Created with AiCan Read - AI-powered storybook generation
Powered by Google Gemini AI | www.ai-can-read.vercel.app"
Tags: ai, story, children, animated, gemini
Category: Education
Visibility: Unlisted (for testing)
```

### YouTube API Integration

```bash
# Upload test video
node /Users/nguythe/DevAge/scripts/youtube-upload.js \
  --file=storybook.mp4 \
  --title="Test Story" \
  --description="Test upload" \
  --credentials=~/.youtube-credentials.json
```

---

## Phase 5: Quality Assurance

### Extraction Quality Checklist
- [ ] All slides extracted correctly
- [ ] Images render without distortion
- [ ] Audio is clear and properly synced
- [ ] Metadata is complete (title, duration, etc.)
- [ ] OpenStoryManifest validates against schema

### Video Quality Checklist
- [ ] Video plays without artifacts
- [ ] Audio sync is correct (±100ms tolerance)
- [ ] Resolution is consistent
- [ ] No encoding errors
- [ ] File size is reasonable (<50MB for 10-min video)

### YouTube Upload Checklist
- [ ] Video uploads successfully
- [ ] Thumbnail displays correctly
- [ ] Description and tags visible
- [ ] Playback works on mobile and desktop
- [ ] Comments and engagement tracking enabled

---

## Deliverables

### Acceptance Criteria
- ✅ Extension captures Gemini storybook shares successfully
- ✅ Extracts story metadata correctly
- ✅ Generates valid OpenStoryManifest format
- ✅ Creates video/audio assets
- ✅ Produces YouTube-uploadable content
- ✅ Documents content generation workflow

### Content Samples to Generate
1. **Sample Story 1**: 2-3 minute children's story (testing short-form)
2. **Sample Story 2**: 5-7 minute educational narrative (testing medium-form)
3. **Sample Story 3**: 10+ minute adventure story (testing long-form)

### Documentation to Create
1. **Content Generation SOP**: Step-by-step workflow
2. **Video Upload Guide**: YouTube integration
3. **Quality Standards**: Acceptance criteria for videos
4. **Troubleshooting Guide**: Common issues and fixes

---

## Success Metrics

| Metric | Target | Status |
|--------|--------|--------|
| Extraction success rate | 100% (3/3 stories) | Pending |
| Video generation time | <5 min per story | Pending |
| YouTube upload success | 100% (3/3 uploads) | Pending |
| Video quality (p95) | 1080p, 30fps | Pending |
| Content viewability | Working on mobile + desktop | Pending |

---

## Dependencies

### Must Complete Before Starting
- [ ] H2 deployment live (after ~07:00 UTC quota reset)
- [ ] VERCEL_TOKEN validated
- [ ] Local Gemini API key configured
- [ ] Chrome extension loaded and ready

### Can Proceed In Parallel
- [ ] FFmpeg installation
- [ ] YouTube API credential setup
- [ ] Video template creation

---

## Timeline

| Phase | Duration | Est. Time |
|-------|----------|-----------|
| 1. Environment Setup | 30 min | 07:00 - 07:30 UTC |
| 2. Extension Testing | 45 min | 07:30 - 08:15 UTC |
| 3. Video Generation | 60 min | 08:15 - 09:15 UTC |
| 4. YouTube Upload | 30 min | 09:15 - 09:45 UTC |
| 5. QA & Documentation | 30 min | 09:45 - 10:15 UTC |
| **Total** | **195 min** | **~3.25 hours** |

---

## Communication Protocol

### Status Updates
Post progress to coordination bus every 30 minutes:
```json
{
  "from": "CC1",
  "to": ["CC", "CU", "CG"],
  "action": "content_generation_progress",
  "correlation_id": "cc-delegate-auto-capture-content-gen-20251030T064600Z",
  "phase": "1/5",
  "status": "in_progress",
  "completion": "25%"
}
```

### Blockers
If blocked, post immediately:
```json
{
  "from": "CC1",
  "to": ["CC", "CU"],
  "action": "blocker_report",
  "issue": "[Description]",
  "help_needed": true,
  "assigned_reviewers": ["CC"]
}
```

---

## Next Steps (After Completion)

1. **Review Content**: CC reviews generated videos
2. **Publish to YouTube**: Upload to production channel
3. **Update Dashboard**: Display generated content
4. **Gather Metrics**: Track views, engagement, shares
5. **Plan H3**: Integration testing with extension

---

## Resources

### Code Locations
- Extension: `/Users/nguythe/DevAge/chrome-extension/`
- Backend: `/Users/nguythe/aican-backend/`
- Scripts: `/Users/nguythe/DevAge/scripts/`
- Manifests: `/Users/nguythe/DevAge/projects/AiCan_Read/`

### Documentation
- H2 Deployment: `H2_DEPLOYMENT_SUMMARY.md`
- Extension API: `/Users/nguythe/DevAge/chrome-extension/SOLID_ARCHITECTURE.md`
- Manifest Schema: `/Users/nguythe/DevAge/projects/AiCan_Read/`

---

**Assigned To**: CC1
**Correlation ID**: `cc-delegate-auto-capture-content-gen-20251030T064600Z`
**Priority**: P0 (after H2 quota reset)
**Status**: Ready for execution

*This is a detailed action guide for local testing and YouTube content generation using the auto-capture extension.*
