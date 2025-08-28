# Connectors Framework

This document describes the connectors architecture that allows AiCan to integrate with external systems for data ingestion, actions and notifications.

## Supported Connectors

- **GitHub**: Provides read and write access to repositories for issue management, code scanning and pull request labeling. Permissions are scoped per repository and require user authorization. Contract tests ensure API stability.
- **Notion**: Accesses pages and databases (e.g. policies, risk registers) and can update records. Operations require explicit page/database selection for security and performance.
- **Google Drive / S3**: Fetches documents, evidence attachments and data exports. Write‑back is optional and controlled via IAM policies.
- **Jira**: Creates and updates tasks, synchronizes incident and issue statuses.
- **Slack / Teams**: Sends notifications, receives user inputs and facilitates human‑in‑the‑loop workflows.
- **Salesforce (optional)**: Connects to CRM data for vendor and customer risk context.

## Architecture

- Connectors are implemented as versioned adapters that expose a uniform interface (`fetch`, `search`, `write`) while hiding API‑specific details.
- Each connector has a configuration file specifying authentication credentials, scopes and rate limits.
- Connectors publish events (e.g. `connector.github.issue_created`) to the event bus to trigger downstream processing.

## Contract Tests

- Automated contract tests verify that connectors adhere to expected request/response schemas and handle error conditions gracefully.
- Tests run in CI to detect breaking changes when upstream APIs evolve and to enforce backwards compatibility.

## Webhooks

- For systems that support webhooks (e.g. GitHub, Jira), AiCan subscribes to relevant events and ingests them via a webhook gateway.
- Webhook handlers validate signatures, enrich events with tenant context and publish them to the event bus.

## Security Considerations

- Connector credentials are stored securely (e.g. Vault or Secrets Manager) and rotated regularly.
- Access scopes follow the principle of least privilege; connectors request only the permissions they need.
- All data from connectors is validated and sanitized before processing to protect against injection and data leaks.
