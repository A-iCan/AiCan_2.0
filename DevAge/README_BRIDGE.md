# AiCan DSM — GitHub‑Native Bridge (No External Hosting)

This repo embeds a **GitHub‑native directive bridge**:
- User Relay signs JSON directives (HMAC‑SHA256) and pushes them to `bridge/inbox/` on branch `bridge-inbox`.
- A GitHub Action verifies **signature + schema + policy**, mints a GitHub App installation token, and performs repo ops:
  - Create a branch `bridge/<correlation_id>`
  - Commit directive payload to the target path
  - Open a PR to `main` and post SOP kickoff comments

## Quick Start (once per repo)

1. **Install the AiCan‑Orchestrator GitHub App** on this repo.
2. Add **repo secrets**: `ORCHESTRATOR_APP_ID`, `ORCHESTRATOR_PRIVATE_KEY`, `BRIDGE_HMAC_SECRET`.
3. Create branch `bridge-inbox` and push this folder structure.
4. Push an initial signed directive (see `tools/signer_cli.py` + `tools/relay_push.sh`).

## Send a Directive (User Relay)

```bash
python3 tools/signer_cli.py \
  --secret "$BRIDGE_HMAC_SECRET" \
  --in samples/inbox_sample.json \
  --out /tmp/signed_directive.json

BRANCH=bridge-inbox bash tools/relay_push.sh /tmp/signed_directive.json
```

The Action will open a PR as **AiCan‑Orchestrator** with labels `SOPv17` and `bridge`.

## Security Notes

* No PATs. All writes use the **GitHub App** via short‑lived installation tokens.
* Signing key never leaves user relay machine. The Action **verifies** signatures; it does not sign.
* Policy checks enforce allowlisted targets and forbidden paths.

