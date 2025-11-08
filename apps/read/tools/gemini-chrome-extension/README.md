# Gemini Storybook Reconstructor — Chrome Extension (MV3)

Automate capture of **images**, **audio**, **CSS**, and **HTML** from dynamic pages (e.g., Gemini Storybook). Rewrites asset paths and downloads a **single ZIP** with `index.html` + `assets/*` + `info.json`.

## Why this works
- Uses **Chrome Debugger / CDP** to fetch response bodies (like DevTools → Network).
- Content script clicks **Listen** and paginates to trigger all audio/image requests.
- Background rewrites paths and **packages ZIP** (no server needed).

## Install (Developer mode)
1. `chrome://extensions` → toggle **Developer mode** (top right).
2. **Load unpacked** → select this `gemini-chrome-extension` folder.
3. Pin the extension.

## Use
1. Open a **Gemini Storybook** share page.
2. Click the extension → **Start Capture**.
3. Wait while it navigates pages and plays audio.
4. Click **Stop & Export** → a ZIP will download.

## Notes
- Autoplay policies: the Start button is your user gesture to allow audio playback.
- WebAudio-only synthesis (no network file) cannot be captured; most Storybook narration is fetched (MP3/OGG) and is captured.
- If some assets are late-loading, increase "Wait per Page".
- The output **sanitizes** scripts but keeps structure for fidelity.

## Contents of ZIP
- `index.html` — sanitized, with all references rewritten to `assets/<hash>.<ext>`
- `assets/` — all captured images/audio/CSS
- `info.json` — metadata, asset map, and a `storyCandidate` if an inline JSON resembling slides/pages was detected

## Legal
Only use on pages/data you own rights to archive. Respect each site's ToS.

