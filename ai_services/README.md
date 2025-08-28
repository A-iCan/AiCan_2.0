# AI Services

The **AI Services** layer provides intelligent analytics and decision-support for the ERM platform. It includes predictive models and generative AI agents that monitor risks, evaluate controls, and assist with remediation.

## Components

- **KRI Forecaster:** A time-series forecasting engine that analyzes key risk indicators (KRIs) and generates alerts for potential threshold breaches or anomalies.
- **Control Effectiveness Scorer:** A machine learning classifier that scores the effectiveness of controls based on historical test results, incident co-occurrence, and contextual factors. Scores are used to prioritize remediation and testing efforts.
- **Root-Cause Suggester:** A retrieval-augmented generator (RAG) that synthesizes data from incidents, policies, and runbooks to propose likely root causes and recommended mitigations for observed issues.
- **Feature Store:** Centralized storage of features derived from ERM data (risks, controls, incidents) enabling consistent model training and inference across services.
- **Evaluation and Guardrails:** A framework for continuous model evaluation, including accuracy metrics, fairness checks, and safeguards against hallucinations. Prompt templates and PII redaction are enforced for generative models.

## Architecture

AI services run as separate microservices within the AiCan platform. Each service exposes a REST/gRPC API for synchronous queries and can emit events to the event bus for asynchronous workflows. Models are containerized for portability and versioned via the MLOps pipeline. They leverage GPU acceleration where appropriate and fallback to CPU when resources are limited.

## Future Directions

- **Causal Inference Models:** Investigate causal modeling techniques to distinguish correlation from causation in risk factors.
- **Reinforcement Learning for Risk Mitigation:** Explore RL agents that can optimize mitigation strategies based on simulated outcomes.
- **User Feedback Loop:** Incorporate feedback from risk managers into model retraining to improve accuracy and relevance.
