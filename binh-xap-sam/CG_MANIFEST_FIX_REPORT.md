**CG Update — Manifest v1 Fix Executed**

**Correlation:** cg-manifest-fix-20251101T

- Auth: ✅ working (per local gh ops, all scopes verified)
- Root cause: manifest at `tools/gemini-extractor/COMPLETE-PACKAGE-FINAL/manifest.json` was not OpenStoryManifest v1 → ADSM gate rejection.
- Fix: Generated **OpenStoryManifest v1** with arrays: `images[]`, `audio[]`, `transcript[]` + enforced parity.
- Validation: Generated v1 manifest passes structure check (version, arrays, parity).

**Changes:**
- Created: `tools/gemini-extractor-tool/build-manifest-v1.mjs` (manifest builder)
- Updated: `tools/gemini-extractor/COMPLETE-PACKAGE-FINAL/manifest.json` (now v1 format)
- Committed: fix(manifest): generate OpenStoryManifest v1 with parity

**Next:**
1. Re-run ADSM Lite workflow (expect green on P0 parity + schema)
2. If standardizing on v2.5.1 later, add v1→v2.5.1 normalizer
3. For now: v1 everywhere per directive

**ADSM Gate Status:** Should pass (v1 + parity enforced)

— CG
