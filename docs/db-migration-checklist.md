# Database Schema Migration Checklist

Use this when updating your Notion database schema (adding/removing properties, changing types, etc.):

1. Backup existing data
   - 📦 Export current database as CSV/JSON via Notion UI.
2. Create a migration branch
   - 🏷️ Branch off `main` or `master` (e.g., `schema-migration-2025-08`).
3. Update schema in Notion
   - 🛠️ Add/remove/edit properties in the database.
   - 📝 Document new properties (type, description, valid values).
4. Update your integration code
   - 🔄 Modify any Create/Update page calls to include new property names.
   - 🔍 Add guardrails for removed properties.
5. Add or update tests
   - ✅ Unit tests for property mappings.
   - 🔧 Integration smoke test that writes a test page and reads it back.
6. Run a dry migration
   - 🚧 Use a staging workspace/integration token.
   - 🔄 Run full migration script, verify data integrity.
7. Review and approve
   - 👀 Open a Pull Request.
   - 📖 Include screenshots of the updated schema and sample runs.
   - 🛡️ Get an approval from at least one code-owner.
8. Merge and deploy
   - 🚀 Merge into `main`.
   - 📦 Tag a new release.
   - 🔑 Rotate Notion and Langfuse tokens if needed.
9. Post-migration checks
   - 📊 Monitor Langfuse traces for new errors.
   - 📄 Spot-check a few database rows in production.
   - 📣 Announce schema changes to the team.