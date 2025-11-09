# Cursor Bridge Automation

The Cursor Bridge workflow connects Team Bus directives to automated execution inside the repository.

- **Trigger:** Any `schema: "v3"` `DIRECTIVE` comment posted to Team Bus issue `#525`.
- **Cursor Tasks:** Every directive emits a Markdown task file in `docs/cursor_tasks/` so IDE agents can see a structured checklist.
- **Jules Dispatch:** When the directive’s `payload.action` starts with `jules_`, the bridge automatically dispatches the task to the Jules engine using `AUTO_CREATE_PR`. the workflow forwards the original pointers and correlation ID, and records the resulting Jules session for monitoring.
- **Status Reporting:** After dispatch, the workflow posts a `STATUS` message (schema v3) back to Team Bus with links to the Jules session, the workflow run, and a search for the forthcoming auto-generated PR.

The automation allows strategists (ChatGPT, Google Gemini, Claude Code 1, or the user) to orchestrate large-scale execution with a single Team Bus directive while preserving SOP v25.1 audit trails. Existing Cursor agents can continue to work from the generated task files, while Jules handles heavy simulations or validation suites in parallel.

