How to attach AGENT_META to PRs (minimal guidance)

- The improver should attach a small machine-readable JSON blob to the PR body or as a hidden comment:
  <!--AGENT_META-->{"confidence":0.98,"lines_changed":45}<!--/AGENT_META-->
- The auto-merge worker reads that blob to make policy decisions.
- If your GitIntegrationManager can add PR body content at creation time, prefer adding metadata there.
- Otherwise, post a small comment (as the App) immediately after PR creation containing the AGENT_META block.

