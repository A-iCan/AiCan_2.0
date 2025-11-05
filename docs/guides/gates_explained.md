# AiCan 2.0 Gates Explained

This document provides a comprehensive explanation of the Phase Gate Decision process used in the AiCan 2.0 project. This process is a critical component of our quality assurance and project governance framework.

## The Phase Gate Decision Process

The Phase Gate Decision process is a structured project management technique used to evaluate the status of a project at the end of each phase and to decide whether to proceed to the next phase. The primary goal of this process is to ensure that projects are on track, meeting their objectives, and aligned with the strategic goals of the AiCan 2.0 project.

Each "Gate" is a formal review meeting where a decision is made to **GO**, **CONDITIONAL**, or **NO-GO** on the project moving forward. This decision is based on a quantitative assessment of the project's performance against a set of predefined criteria.

## The KIO Framework

The KIO (Keep/Integrate/Omit) framework is used to structure the evaluation at each gate. The project is assessed across four key categories:

1.  **Keep**: Features, processes, or outcomes that are performing well and should be retained.
2.  **Integrate**: New features, improvements, or feedback that should be incorporated into the project.
3.  **Omit**: Features, processes, or components that are underperforming or no longer aligned with the project's goals and should be removed.

## The NNP Score

The NNP (Net Negative Pressure) score is a weighted score that is calculated based on the KIO assessment. The score is calculated from four categories, each with a specific weight:

*   **Trust & Security** (40%)
*   **Strategic Alignment** (30%)
*   **Business Value** (20%)
*   **Technical Feasibility** (10%)

The scores for each category are normalized and then multiplied by their respective weights. The sum of these weighted scores gives the final NNP score.

### Decision Criteria

The NNP score is used to make the final GO/CONDITIONAL/NO-GO decision:

*   **GO**: NNP score >= 0.7
*   **CONDITIONAL**: 0.4 <= NNP score < 0.7
*   **NO-GO**: NNP score < 0.4

## Example

The gate decision process is automated by the `execute_gate_decision.py` script. This script takes a JSON file with the gate criteria as input and produces a JSON file with the decision as output.

### Input Criteria JSON (`gate_criteria.json`)

```json
{
  "gate_name": "Gate 4.0 - System Optimization",
  "criteria": {
    "trust_and_security": {
      "weight": 0.4,
      "score": 0.85
    },
    "strategic_alignment": {
      "weight": 0.3,
      "score": 0.9
    },
    "business_value": {
      "weight": 0.2,
      "score": 0.75
    },
    "technical_feasibility": {
      "weight": 0.1,
      "score": 0.6
    }
  }
}
```

### Output Decision JSON (`gate_decision.json`)

```json
{
  "gate_name": "Gate 4.0 - System Optimization",
  "nnp_score": 0.82,
  "decision": "GO",
  "timestamp": "2025-11-04T22:48:04Z"
}
```
