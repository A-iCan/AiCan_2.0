# TAA (Triple Assessment Agents) - Code Review System

## Overview

The Triple Assessment Agents (TAA) system provides automated quality gates for all code changes in the AiCan repository. TAA consists of three specialized agents that work together to ensure code quality, statistical rigor, and experimental validity.

## TAA Agent Roles

### TAA1co - Code Quality Agent
**Status:** ✅ Active (Automated via GitHub Actions)

**Responsibilities:**
- Automated code review on all pull requests
- Static analysis and linting
- Security vulnerability scanning
- Code quality scoring

**Tools Used:**
- `pylint` - Python code quality checker
- `bandit` - Security vulnerability scanner
- `flake8` - Style guide enforcement
- `mypy` - Static type checker (Python)

**Quality Gates:**
- **APPROVED:** Quality score ≥ 0.80
- **CONDITIONAL:** Quality score 0.70-0.79 (passes but needs improvement)
- **REJECTED:** Quality score < 0.70 (blocks merge)

**Critical Issues:**
- Any critical security issue results in automatic REJECTION
- Zero tolerance for high-severity vulnerabilities

**Workflow:** `.github/workflows/taa-code-review.yml`

### TAA1st - Statistical Validation Agent
**Status:** ⏳ Planned (Future Implementation)

**Responsibilities:**
- Validates statistical rigor of experiments
- Ensures hypothesis testing compliance
- Verifies sample sizes and power analysis

**Quality Gates:**
- n ≥ 30 for alpha testing
- Power ≥ 0.80 for production
- p < 0.05 for statistical significance
- Effect size ≥ 20% for practical significance

### TAA1sc - Scientific Protocol Agent
**Status:** ⏳ Planned (Future Implementation)

**Responsibilities:**
- H0M (Hypothesis-Outcome-Measurement) protocol validation
- KIO (Keep/Integrate/Omit) scoring validation
- Experimental design review
- Verification evidence assessment

**Quality Gates:**
- H0M protocol compliance
- KIO score calculation (0.0-1.0)
- Verification timestamp < 5 minutes

## How TAA Code Review Works

### 1. Trigger
TAA1co automatically runs when:
- A pull request is opened
- New commits are pushed to an open PR
- PR is reopened
- Code files are modified (`.py`, `.js`, `.ts`, `.go`, `.java`)

### 2. Analysis Process

```
┌─────────────────────────────────────────────────┐
│ 1. Checkout code and get changed files         │
├─────────────────────────────────────────────────┤
│ 2. Setup analysis environment                  │
│    - Install Python 3.11                       │
│    - Install linting tools                     │
├─────────────────────────────────────────────────┤
│ 3. Run code quality checks                     │
│    - Pylint (style & quality)                  │
│    - Bandit (security analysis)                │
│    - Count issues by severity                  │
├─────────────────────────────────────────────────┤
│ 4. Calculate quality score                     │
│    - Base score from issue count               │
│    - Penalty for critical issues (-0.2)        │
├─────────────────────────────────────────────────┤
│ 5. Make gate decision                          │
│    - APPROVED (≥ 0.80)                         │
│    - CONDITIONAL (0.70-0.79)                   │
│    - REJECTED (< 0.70)                         │
├─────────────────────────────────────────────────┤
│ 6. Report results                              │
│    - Post PR comment with full report          │
│    - Set commit status                         │
│    - Upload artifacts                          │
└─────────────────────────────────────────────────┘
```

### 3. Reporting

TAA1co generates a detailed report including:
- List of analyzed files
- Linting results (Pylint output)
- Security findings (Bandit output)
- Issue counts (total, critical, security)
- Overall quality score
- Gate decision with reasoning

The report is posted as a PR comment and available in GitHub Actions artifacts.

### 4. Status Checks

TAA1co sets a GitHub commit status:
- ✅ **Success:** APPROVED or CONDITIONAL
- ❌ **Failure:** REJECTED

Branch protection rules can require TAA1co approval before merging.

## Developer Workflow

### Before Creating a PR

1. **Run local linting:**
   ```bash
   # Python
   pylint your_file.py
   bandit -r your_directory/
   
   # JavaScript/TypeScript
   npm run lint
   ```

2. **Fix critical issues:**
   - Address any security vulnerabilities
   - Resolve major code quality issues
   - Aim for quality score ≥ 0.80

### After Creating a PR

1. **Wait for TAA1co assessment:**
   - Check GitHub Actions tab for workflow run
   - Review TAA1co comment on your PR

2. **If APPROVED:**
   - ✅ Proceed with code review and merge process

3. **If CONDITIONAL:**
   - ⚠️ Consider addressing issues before merge
   - Document reasons if accepting current quality
   - May merge with approval

4. **If REJECTED:**
   - ❌ Must fix critical issues
   - Re-push commits to trigger new assessment
   - Cannot merge until APPROVED or CONDITIONAL

## Quality Score Calculation

```python
# Base score from issue count
if total_issues == 0:
    score = 1.0
elif total_issues <= 5:
    score = 0.9
elif total_issues <= 10:
    score = 0.8
elif total_issues <= 20:
    score = 0.7
else:
    score = 0.6

# Apply penalty for critical security issues
if critical_issues > 0:
    score -= 0.2
```

## Integration with SOP v22

TAA code review enforces SOP v22 requirements:

- **§1 Agent Topology:** TAA agents in Autonomous Layer
- **§8 Decision Framework:** KASD + KIO methodology
- **§9 Adversarial Testing:** Mandatory validation gates
- **§11 SVC:** Service Value Coefficient for autonomous PRs

### SOP v22 References

> **§1 Agent Topology - Autonomous Layer:**
> - **Tu (TU):** User proxy, final approval
> - **Subagents:** Specialized agents (TAA1st, TAA1sc, TAA1co)

> **§8 Decision Framework (KASD + KIO):**
> - **KASD:** Know → Assess → Strategize → Decide
> - **KIO:** Keep → Integrate → Omit

> **§9 Adversarial Testing:**
> Every P0 claim requires adversarial validation:
> - Question every assumption
> - Verify file paths
> - Test failure modes

## Configuration

### Workflow Configuration

File: `.github/workflows/taa-code-review.yml`

Key parameters:
- **Timeout:** 10 minutes
- **Python version:** 3.11
- **Trigger paths:** `**.py`, `**.js`, `**.ts`, `aican/**`, `DevAge/**`
- **Quality threshold:** 0.70

### Branch Protection Rules

Recommended branch protection settings:
```yaml
required_status_checks:
  - TAA1co - Code Quality
  - TAA Assessment Summary
```

## Troubleshooting

### TAA1co Failed with False Positives

If TAA1co reports issues that are false positives:

1. **For Python:** Add `# pylint: disable=rule-name` comments
2. **For security:** Add `# nosec` comment if false positive confirmed
3. **Document reasoning:** Add explanation in PR description

### Quality Score Lower Than Expected

Common causes:
- Too many imports (> 10) - Consider refactoring
- File too large (> 500 lines) - Split into modules
- Missing docstrings
- Complex code (high cyclomatic complexity)

### Workflow Not Triggering

Check:
1. File paths match trigger patterns
2. PR is not in draft mode
3. GitHub Actions enabled for repository
4. Workflow file syntax is valid

## Future Enhancements

### AiCan Scientific Notebook Integration (SOP v22 Requirement)

**Requirement:** TAA agents must autonomously analyze the AiCan Scientific Notebook containing VERBATIM activities from all agents and subagents.

#### Scientific Notebook Architecture

**Database:** `episodic_memory.db`
- **Location:** Repository root
- **Schema:** Episodic entries with agent_id, content, metadata, timestamps
- **Content:** VERBATIM logs of all agent activities
- **Size:** 7,536+ activity entries (per dashboard)

#### TAA Autonomous Analysis System (Planned)

```python
# TAA Persistent Monitor Architecture
class TAAScientificNotebookAnalyzer:
    """
    Autonomous TAA system that:
    1. Polls episodic_memory.db every 60s
    2. Analyzes new activities VERBATIM
    3. Runs experiments on patterns found
    4. Integrates improvements back into system
    """
    
    def analyze_activities(self):
        # TAA1st: Statistical analysis of activity patterns
        # TAA1sc: Scientific method - hypothesis testing
        # TAA1co: Code quality trends and improvements
        pass
    
    def autonomous_experiment(self, hypothesis):
        # Run controlled experiments on identified patterns
        # Validate with H0M protocol (SOP v22 §8)
        pass
    
    def integrate_improvements(self, validated_change):
        # KIO decision (Keep/Integrate/Omit)
        # Autonomous PR creation for improvements
        pass
```

#### Integration Points

1. **TAA1st (Statistician) + Notebook:**
   - Analyze activity frequency distributions
   - Identify statistically significant patterns
   - Detect anomalies in agent behavior
   - Hypothesis generation from data

2. **TAA1sc (Scientist) + Notebook:**
   - Apply scientific method to observations
   - Design and run controlled experiments
   - H0M protocol validation
   - Document findings in outcome_locks/

3. **TAA1co (Code Agent) + Notebook:**
   - Analyze code quality trends over time
   - Learn from past improvements
   - Identify recurring anti-patterns
   - Proactive refactoring suggestions

#### Persistent Monitoring Loop

```
┌─────────────────────────────────────────────┐
│ TAA Autonomous Analysis Cycle (Every 60s)  │
├─────────────────────────────────────────────┤
│ 1. Read episodic_memory.db (new entries)   │
│ 2. TAA1st: Statistical analysis             │
│ 3. TAA1sc: Hypothesis generation            │
│ 4. TAA1co: Code pattern analysis            │
│ 5. Consensus decision (all 3 TAA agents)    │
│ 6. Experiment design (if hypothesis strong) │
│ 7. Run experiment (isolated environment)    │
│ 8. Validate results (H0M protocol)          │
│ 9. KIO decision (Keep/Integrate/Omit)       │
│ 10. Create PR or update_locks/ if KEEP      │
└─────────────────────────────────────────────┘
```

#### Implementation Roadmap

**Phase 1: Scientific Notebook Reader** ⏳
- TAA agents read episodic_memory.db
- Parse VERBATIM activity logs
- Build activity timeline and patterns

**Phase 2: Analysis Engine** ⏳
- TAA1st: Statistical pattern detection
- TAA1sc: Hypothesis generation
- TAA1co: Code quality correlation

**Phase 3: Autonomous Experimentation** ⏳
- Isolated experiment execution
- H0M protocol validation
- Outcome lock generation

**Phase 4: System Integration** ⏳
- Automatic PR creation for improvements
- Self-improving code quality
- Continuous learning from all agents

### TAA1st (Statistician) - Planned
- Automated hypothesis validation
- Sample size verification
- Power analysis checks
- Statistical significance testing
- **+ Scientific Notebook statistical analysis**

### TAA1sc (Scientist) - Planned
- H0M protocol enforcement
- KIO score validation
- Experiment design review
- Evidence timestamp verification
- **+ Autonomous experimentation from Notebook insights**

### Enhanced TAA1co Features - Roadmap
- Multi-language support (JavaScript, TypeScript, Go, Java)
- Custom quality rules per project
- Machine learning-based code review
- Integration with Tu Agent for approval workflow
- Automated code improvement suggestions
- **+ Learn from historical code quality trends in Notebook**

## References

- **SOP v22:** `/DevAge/docs/SOP_V22.md`
- **SOP v13 (Legacy):** `/DevAge/SOP_v13.md`
- **Workflow:** `.github/workflows/taa-code-review.yml`
- **PR Templates:** 
  - `.github/pull_request_template.md`
  - `.github/PULL_REQUEST_TEMPLATE_SOP_V22.md`
- **Dashboard:** Producer console shows TAA agent status

## Support

For issues or questions about TAA code review:
1. Check workflow run logs in GitHub Actions
2. Review TAA1co PR comment for specific issues
3. Consult SOP v22 §1, §8, §9 for requirements
4. Contact repository maintainers

---

**Last Updated:** 2025-10-29  
**Version:** 1.0.0  
**Status:** TAA1co Active, TAA1st/TAA1sc Planned
