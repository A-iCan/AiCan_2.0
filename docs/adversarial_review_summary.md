# Adversarial 5-Mode Review Summary

This document records the strategic decisions from the "Adversarial 5-mode review" conducted on 2025-11-09.

## Keep

The following components are considered core to the architecture and will be maintained and prioritized:

*   **Google-native coordination (Pub/Sub):** All primary, durable, and event-driven coordination between agents and services will use Google Cloud Pub/Sub.
*   **Secret-managed Jules key:** API keys and other secrets for services like Jules must be securely stored and accessed via Google Cloud Secret Manager. No inline keys in code.
*   **Cloud Run host:** Google Cloud Run is the preferred hosting environment for services and agents.

## Integrate

The following components will be integrated into the system but in a limited or subordinate capacity:

*   **GitHub `repository_dispatch` as a shim:** The `repository_dispatch` mechanism will be used only as an ingress point or "shim" to trigger the primary Pub/Sub coordination flow. It is not to be used for durable or core coordination logic.

## Omit

The following components and patterns will be deprecated and removed from the system:

*   **Vercel path:** The Vercel path for service invocation is to be omitted due to a history of 100% invocation failures.
*   **Dependency on GitHub Actions for core coordination:** The system must not rely on GitHub Actions being enabled for its core coordination loops. The primary path must be through Pub/Sub, which is independent of GitHub Actions' status.
