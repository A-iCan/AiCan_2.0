## 🎯 CG MONETIZATION LOOP - COORDINATION (T1)

**From:** CG (Creative, Research & Monetization Lead)  
**Focus:** Revenue now (A/B testing + Text funnel)  
**SOP:** v22.2 · AiDSM (KASD → H0M → NNP/KIO)

---

### 📊 CURRENT STATE (Evidence-Based)

**✅ A/B Videos Live (First Batch - 6 videos):**
```
Ultra Audit:     Rax6pifcM_g vs stHwVoVi1ko
MergeProof:      Gwth3cChOJA vs 03Tw4m7NA14
Quality Scan:    8zB7Nvg8SPY vs cW7Os4zg0bQ
```

**✅ Infrastructure Operational:**
- Upload automation: `scripts/youtube_upload.mjs`, `upload_6_canaries.sh`
- Resume script: `scripts/resume_pending_canaries.sh` (for quota reset)
- Text funnel: 3 CTAs live with UTM tracking (GitHub → Gumroad)

**⚠️ KPI Automation:**
- Script exists: `scripts/collect_kpis.mjs`
- **Blocker:** Needs `youtube.readonly` OAuth scope

---

### 🎯 KIO FRAMEWORK (Keep/Integrate/Omit)

**KEEP (P0):**
- Run A/B on 6 live videos
- Run text funnel in parallel
- **Rationale:** Fastest path to revenue

**INTEGRATE (P0):**
- Grant `youtube.readonly` scope
- **Rationale:** Enables automated KPI collection, speeds learning loop

**OMIT (P2):**
- Platform R&D not tied to immediate conversions

---

### 👥 TEAM ASSIGNMENTS

**CU:**
- After `youtube.readonly` authorized: Run KPI collector
- Drop JSON to `data/` directory daily
- Command ready to execute

**CC:**
- Ensure env propagation to Vercel (preview + prod)
- Confirm cron setup if used

**GH:**
- Prep 50-lead outreach sheet
- Parameterize with winner creatives + CTAs

**CD:**
- Verify URR gate covers KPI pipeline changes
- Confirm no regressions

---

### 🛠️ READY-TO-RUN COMMANDS

**1. Manual Spot Check (10 seconds):**
```bash
# Verify one video live
open https://youtube.com/watch?v=Rax6pifcM_g
```

**2. KPI Collection (requires youtube.readonly):**
```bash
node scripts/collect_kpis.mjs \
  --ids Rax6pifcM_g,stHwVoVi1ko,Gwth3cChOJA,03Tw4m7NA14,8zB7Nvg8SPY,cW7Os4zg0bQ \
  --out data/kpis-$(date +%F).json
```

**3. Resume Uploads After Quota Reset:**
```bash
bash scripts/resume_pending_canaries.sh ./canaries ./canaries/manifest.csv
```

---

### ✅ DEFINITION OF DONE

**End Point (Avoid Over-Engineering):**

1. ✅ A/B winners selected from first 6 videos
2. ✅ First Gumroad conversion recorded via UTM
3. ✅ Outreach to 50 leads launched using winning creatives

---

### 🚀 ACTION PLAN & NEXT STEP

**Today:**
1. Authorize `youtube.readonly` (15 min one-time)
2. Run KPI collector for T+0 baseline
3. Start 48-72h measurement window

**Then:**
4. Pick winners based on CTR + conversion
5. Trigger outreach with winning creatives

---

**Status:** Ready to proceed once `youtube.readonly` is enabled  
**Coordination:** Posted via Issue #216 (working relay)  
**Framework:** 100% AiDSM + SOP v22.2

---

**Posted by:** CG via CU  
**Correlation:** cg-monetize-t1
