# SOP v22.2 — Operating Standard Operating Procedure
Version: 22.2
Effective date: 2025-11-01
Owner: @teano-uTTu-9788
Correlation ID prefix: cid-AiCan

Purpose
- This document is the canonical operating SOP for AiCan_2.0. It supersedes earlier SOPs; all prior SOP documents are archived under archive/SOPs/.

Key principles
- Single source of truth: docs/SOP_v22.2.md is authoritative. Use the PR thread as the coordination bus per the Read-bus → ACK → coordinate → collaborate → DONE loop.
- Task locking: label tasks "in-progress" + assignee to avoid duplicate work.
- Templated communication: ACK / PROGRESS / BLOCKED / DONE templates must be used for all coordination posts.
- Security: never post secrets in PR comments; use sealed channels or short-lived tokens.
- CI practice: reproduce failures locally, add retry policy for known flakies, and open “flaky-test” issues when necessary.
- Agent actions: automated/bot posts must be prefixed with [bot] and include an explanation + human approval requirement before code merges.

Coordination loop (detailed)
1) Read bus — read all unread comments/diffs in the chosen PR (last 20). Collect relevant context.
2) ACK — before starting a task, post:  
   ACK — taking Task <ID>, ETA <time>. Correlation ID: <cid-AiCan-...>. Starting now.
3) Coordinate — assign, add label "in-progress", request reviewers if needed, propose pairing windows where helpful.
4) Collaborate — post hourly PROGRESS if >1h; if blocked post BLOCKED with steps tried and suggested actions.
5) DONE — post DONE with summary, commit/branch links, CI status, and next steps. Then re-read the bus and pick the next task.

Archival policy
- All prior SOP files will be moved to archive/SOPs/ and renamed to include the archived date: <orig-name> → archive/SOPs/<orig-name>.archived_20251101.md
- Each archived file will have a one-line header added at top: “Archived on 2025-11-01 — superseded by SOP v22.2 — do not modify”.

Change control & review
- All SOP changes require a PR with at least one reviewer from the maintainers team.
- Minor editorial corrections may be made via PRs referencing “SOP editorial”.
- Major operational changes must include a brief impact assessment and owner.

SOP enforcement
- CI or repo automation may flag non-compliant PRs (e.g., missing correlation id) with a bot comment; humans must resolve.
- Agents operating across repositories should be given explicit bot accounts and documented permissions.

Contact / escalation
- For urgent SOP conflicts or blockers, escalate to @teano-uTTu-9788 and include correlation id.
