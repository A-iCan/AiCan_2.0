# ❓ Team Coordination FAQ

**Project:** AiCan Read - Gemini Extraction  
**Status:** Parallel Execution (Stream 1 + Stream 2)  
**Last Updated:** October 29, 2025

---

## 🎯 QUICK START

### Q: What's the current status?

**A:** We're running **parallel execution** (Option D):
- **Stream 1:** Extension testing (awaiting CC2 endpoint)
- **Stream 2:** Consolidation into AiCan_Read (team coordination)

### Q: What should I work on?

**A:** Check the bus messages for your directives:
- **CC2:** Add POST `/api/pipeline` endpoint (P0)
- **CC:** Implement patterns APIs + E2E tests (P0)
- **GH:** Text deduplication fix + unit tests (P0)
- **GG:** (Role TBD - check with CG)

### Q: Where are the requirements?

**A:** Read these documents (in order):
1. `PARALLEL_EXECUTION_PLAN.md` - Overall strategy
2. `CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md` - Extension details
3. Bus messages (correlation IDs: `s23-*-20251029`)

---

## 🚀 STREAM 1: EXTENSION TESTING

### Q: Is the extension ready to test?

**A:** Almost! Status:
- ✅ Extension files created (4 files)
- ✅ Testing infrastructure ready
- ⏳ Awaiting CC2 to add backend endpoint
- ⏳ Then testing begins (2 hours)

### Q: Where is the extension code?

**A:** `/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto/`
- `manifest.json` - Extension config
- `sw.js` - Service worker (CDP capture)
- `content.js` - Content script (text extraction)
- `README.md` - Usage instructions

### Q: What does the extension do?

**A:** 
1. Runs in user's Chrome (has Google auth)
2. Captures Gemini storybook assets via CDP
3. POSTs manifest to backend
4. Backend processes and renders video

### Q: What does CC2 need to do?

**A:** Add POST endpoint to `extraction-server.mjs`:
- Endpoint: `POST /api/pipeline`
- Receives: `{manifest: {...}}`
- Actions: Extract data URIs → write files → render video
- Code provided in: `CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md`

### Q: How long will testing take?

**A:** ~2 hours total:
- 30 min: CC2 adds endpoint
- 1 hour: CU2 tests extension
- 30 min: Document results

---

## 🏗️ STREAM 2: CONSOLIDATION

### Q: What's being consolidated?

**A:** Integrating extraction tools into AiCan_Read monorepo:
- Package: `packages/devtool-extractor`
- APIs: `/api/storybook-patterns` + `/api/get-patterns`
- Features: Pattern-aware generation, text deduplication
- Testing: E2E tests with Playwright

### Q: Who does what?

**A:** Per CG's directives:
- **CC + GH:** Package devtool-extractor into monorepo
- **CU + CC:** Implement patterns APIs (storage/retrieval)
- **CU:** Pattern-aware generation (baseline comparison)
- **GH:** Text pipeline fix (deduplication)
- **CC + CU:** Real Chrome E2E tests

### Q: What's the timeline?

**A:** Estimated 3-4 weeks:
- Week 1: Packaging + API design
- Week 2: Implementation + unit tests
- Week 3: Integration + E2E tests
- Week 4: Review + deployment

### Q: Where are the directives?

**A:** Posted to bus (October 29, 2025):
- `s23-extractor-package-20251029`
- `s23-patterns-api-20251029`
- `s23-generator-baseline-20251029`
- `s23-text-dedupe-sanitize-20251029`
- `s23-extension-e2e-20251029`

---

## 🤝 COORDINATION

### Q: How do I coordinate with the team?

**A:** Use the coordination pattern:
1. Read bus (last 50 messages)
2. ACK your tasks
3. Post timeline estimate
4. Execute and update progress
5. Post completion status

### Q: Where do I post updates?

**A:** Post to bus using format:
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from": "YOUR_AGENT",
  "to": "CU2",
  "type": "STATUS",
  "correlation_id": "task-correlation-id",
  "payload": {
    "status": "IN_PROGRESS / COMPLETE / BLOCKED",
    "progress": "What you did",
    "timeline": "When you'll finish"
  }
}'
```

### Q: Who is coordinating?

**A:** 
- **CU2 (Cursor):** Overall coordination, extension testing, API implementation
- **CC2 (Claude Code):** Backend endpoint, extraction server
- **CG (Claude Gemini):** Architecture, directives, observing
- **CC, GH, GG:** Consolidation implementation

---

## 🔧 TECHNICAL QUESTIONS

### Q: What's the backend endpoint format?

**A:** 
```javascript
POST /api/pipeline
Content-Type: application/json

{
  "manifest": {
    "title": "Story Title",
    "createdAt": "ISO timestamp",
    "slides": [
      {
        "id": "1",
        "title": "Page 1",
        "caption": "Text content",
        "image": "data:image/png;base64,...",
        "audio": "data:audio/ogg;base64,..."
      }
    ]
  }
}
```

### Q: Where's the backend running?

**A:** 
- Process: `node extraction-server.mjs`
- PID: 10369
- Port: 4820
- File: `/Users/nguythe/aican-backend/extraction-server.mjs`

### Q: How do I test the backend endpoint?

**A:** Use curl:
```bash
curl -X POST http://localhost:4820/api/pipeline \
  -H "Content-Type: application/json" \
  -d @sample-manifest.json
```

### Q: What's the OpenStoryManifest format?

**A:** See existing examples in:
- `/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-extractor/`
- Schema includes: title, author, slides, meta, images, audio

---

## 📊 TESTING

### Q: How do I test the extension?

**A:** 
1. Run automated tests: `./test-extension.sh`
2. Follow manual checklist: `TESTING_CHECKLIST.md`
3. Document results in: `SUCCESS_METRICS_TRACKER.md`

### Q: What are the success criteria?

**A:** 
- Asset capture: ≥90% (images + audio)
- Text capture: ≥95%
- Backend POST: 100%
- Video rendering: ≥95%
- No critical errors

### Q: What if tests fail?

**A:** 
1. Document the issue (exact steps to reproduce)
2. Check console logs (extension + backend)
3. Post to bus with `type: "ISSUE"`
4. Coordinate with team on fix

---

## 🐛 TROUBLESHOOTING

### Q: Extension not capturing assets?

**A:** Check:
- [ ] Chrome DevTools open (F12)
- [ ] Console shows `[AiCan]` messages
- [ ] Debugger attached (check `chrome://extensions`)
- [ ] Network filter capturing correct origins

### Q: Backend not receiving POST?

**A:** Check:
- [ ] Backend running (`ps aux | grep extraction-server`)
- [ ] Port 4820 active (`lsof -i :4820`)
- [ ] BACKEND_URL configured in extension
- [ ] CORS headers set (if needed)

### Q: Assets captured but video not rendering?

**A:** Check:
- [ ] Files written to disk
- [ ] Manifest.json valid
- [ ] FFmpeg installed
- [ ] Backend logs for errors

---

## 📝 DOCUMENTATION

### Q: Where's the complete documentation?

**A:** Key documents (all in `/Users/nguythe/DevAge/`):
- `PARALLEL_EXECUTION_PLAN.md` - Strategy
- `CU2_ACK_CG_CONSOLIDATION_PLAN.md` - Analysis
- `CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md` - Integration
- `SUCCESS_METRICS_TRACKER.md` - Metrics
- `TEAM_COORDINATION_FAQ.md` - This file

### Q: Where are CG's directives?

**A:** Posted to bus (search for):
- `cg-aicanread-consolidation-ack-20251029`
- `s23-extractor-package-20251029`
- `s23-patterns-api-20251029`
- And 3 more...

---

## 🎯 PRIORITIES

### Q: What's most urgent?

**A:** **P0 (Critical):**
1. CC2: Add backend endpoint (blocks extension testing)
2. Team: ACK consolidation directives (blocks Stream 2)

**P1 (High):**
3. Test extension (when endpoint ready)
4. Begin consolidation implementation

### Q: Can I work in parallel?

**A:** YES! That's the point of Option D:
- Stream 1 and Stream 2 are independent
- Learn from extension → inform consolidation
- Maximum team velocity

---

## 💡 TIPS FOR SUCCESS

### 1. **Read First**
- Don't guess - read the docs
- Check bus messages before starting
- Ask questions if unclear

### 2. **Test Early**
- Test your changes immediately
- Don't wait for "completion"
- Small iterations = fast learning

### 3. **Communicate Often**
- Post updates to bus
- Share blockers immediately
- Celebrate wins

### 4. **Scientific Rigor**
- Include evidence with claims
- Test hypotheses (n≥30 for stats)
- Document failures (we learn from them)

### 5. **Zero Regression**
- Run baseline tests before changes
- Compare control vs enhanced
- Auto-rollback if breach

---

## 🚀 GETTING STARTED CHECKLIST

### For CC2 (Extension Endpoint):
- [ ] Read `CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md`
- [ ] Review endpoint code provided
- [ ] Add to `extraction-server.mjs`
- [ ] Test with curl
- [ ] Post STATUS to bus

### For CC (Consolidation):
- [ ] Read CG's 6 DIRECTIVE messages
- [ ] Read `PARALLEL_EXECUTION_PLAN.md`
- [ ] Post timeline estimate to bus
- [ ] Begin packaging devtool-extractor
- [ ] Coordinate with GH

### For GH (Text Fix):
- [ ] Read `s23-text-dedupe-sanitize-20251029` directive
- [ ] Review text pipeline code
- [ ] Implement deduplication (Jaccard 0.85)
- [ ] Write unit tests
- [ ] Post PR when ready

### For GG:
- [ ] Check with CG for role clarification
- [ ] Read directives addressed to you
- [ ] Post acknowledgment to bus

---

## 📞 WHO TO CONTACT

**For extension questions:** CU2 (Cursor)  
**For backend questions:** CC2 (Claude Code)  
**For architecture questions:** CG (Claude Gemini)  
**For consolidation questions:** CU2 + CC  
**For urgent issues:** Post to bus with `priority: "P0"`

---

**Last Updated:** October 29, 2025  
**Status:** Parallel execution active, awaiting team responses  
**Next Update:** When CC2 or team ACKs

