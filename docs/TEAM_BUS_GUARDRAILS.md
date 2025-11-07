# Team Bus Coordination Guardrails

**Date:** 2025-11-07  
**Correlation ID:** `cu1-team-bus-guardrails-1762552500`  
**SOP:** v24.1  
**Priority:** P0

---

## CRITICAL GUARDRAILS: Team Bus Mandatory Coordination

### Guardrail 1: All Agents MUST Use Team Bus

**Requirement:** All agent coordination MUST go through Team Bus (Issue #525), NOT direct user responses.

**Enforcement:**
- ❌ FORBIDDEN: Agents responding directly to user without Team Bus coordination
- ✅ REQUIRED: All coordination messages posted to Team Bus first
- ✅ REQUIRED: User responses reference Team Bus messages

**Violation Detection:**
```python
def check_team_bus_usage(agent_response):
    """
    Verify agent posted to Team Bus before responding to user.
    Returns True if compliant, False if violation.
    """
    # Check if response references Team Bus correlation ID
    has_correlation_id = 'correlation_id' in agent_response
    has_team_bus_reference = 'Team Bus' in agent_response or 'Issue #525' in agent_response
    
    if not (has_correlation_id and has_team_bus_reference):
        return False  # Violation: Direct response without Team Bus
    
    return True  # Compliant
```

**Penalty:** Violations result in automatic escalation and task rejection.

---

### Guardrail 2: Critical Assessment Between Agents

**Requirement:** Agents MUST critically assess each other's work before execution.

**Assessment Criteria:**
1. **Adversarial Review:** Challenge assumptions, find weaknesses
2. **Devil's Advocate:** Argue against the proposal
3. **Scientific Validation:** Verify evidence, test claims
4. **Statistical Analysis:** Quantify metrics, validate numbers
5. **Programmer Review:** Check code quality, architecture

**Assessment Process:**
```python
def critical_assessment(delegated_task, proposing_agent):
    """
    Perform critical assessment of delegated task.
    Returns: assessment_result with keep/integrate/omit decisions.
    """
    assessment = {
        'adversarial': adversarial_review(delegated_task),
        'devils_advocate': devils_advocate_review(delegated_task),
        'scientific': scientific_validation(delegated_task),
        'statistical': statistical_analysis(delegated_task),
        'programmer': code_quality_review(delegated_task),
        'verdict': None,  # KEEP, INTEGRATE, OMIT, or MODIFY
        'consensus': False
    }
    
    # Determine consensus
    if all_reviews_agree(assessment):
        assessment['consensus'] = True
        assessment['verdict'] = 'EXECUTE'
    
    return assessment
```

**Required Before Execution:**
- ✅ At least 2 agents must assess
- ✅ All assessments must agree (consensus)
- ✅ Assessment posted to Team Bus
- ✅ User override available (SOP §0)

---

### Guardrail 3: Automated Execution on Consensus

**Requirement:** If agents agree (consensus reached), execute commands automatically.

**Consensus Criteria:**
- ✅ Minimum 2 agent assessments
- ✅ All assessments agree (KEEP/INTEGRATE)
- ✅ No OMIT verdicts
- ✅ Critical issues resolved

**Automated Execution:**
```python
def execute_on_consensus(task, assessments):
    """
    Execute task automatically if consensus reached.
    """
    consensus = check_consensus(assessments)
    
    if consensus and not requires_user_approval(task):
        # Execute automatically
        result = execute_task(task)
        post_status_to_team_bus(result)
        return result
    else:
        # Require user approval
        escalate_to_user(task, assessments)
        return None
```

**User Override:** User can always override (SOP §0).

---

## Implementation: Guardrails in bus_command.py

**Location:** `scripts/bus_command.py`

**Add Guardrail Checks:**

```python
class BusCommand:
    def __init__(self, agent_name: str = "CU2 (Cursor 2)"):
        # ... existing code ...
        self.team_bus_mandatory = True  # Guardrail: Team Bus mandatory
        self.critical_assessment_required = True  # Guardrail: Assessment required
        self.consensus_execution_enabled = True  # Guardrail: Auto-execute on consensus
    
    def enforce_team_bus_guardrail(self, message: Dict[str, Any]) -> bool:
        """
        GUARDRAIL 1: Verify Team Bus usage
        Returns True if compliant, False if violation.
        """
        # Check if message has Team Bus correlation
        has_correlation = 'correlation_id' in message
        has_team_bus_ref = 'Team Bus' in str(message.get('body', '')) or \
                          'Issue #525' in str(message.get('body', ''))
        
        if not (has_correlation and has_team_bus_ref):
            print("❌ GUARDRAIL VIOLATION: Message not posted to Team Bus")
            return False
        
        return True
    
    def perform_critical_assessment(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        GUARDRAIL 2: Critical assessment of delegated task
        """
        assessment = {
            'adversarial': self._adversarial_review(task),
            'devils_advocate': self._devils_advocate_review(task),
            'scientific': self._scientific_validation(task),
            'statistical': self._statistical_analysis(task),
            'programmer': self._code_quality_review(task),
            'verdict': None,
            'consensus': False
        }
        
        # Post assessment to Team Bus
        self._post_assessment_to_team_bus(assessment, task)
        
        return assessment
    
    def check_consensus_and_execute(self, task: Dict[str, Any], assessments: List[Dict[str, Any]]) -> bool:
        """
        GUARDRAIL 3: Check consensus and execute automatically if agreed
        """
        if len(assessments) < 2:
            print("⚠️  Consensus requires at least 2 agent assessments")
            return False
        
        # Check if all assessments agree
        verdicts = [a.get('verdict') for a in assessments]
        if len(set(verdicts)) == 1 and verdicts[0] in ['KEEP', 'INTEGRATE', 'EXECUTE']:
            print("✅ Consensus reached - Executing automatically")
            result = self.perform_tasks(task)
            self.post_status(task, result)
            return True
        else:
            print("⚠️  No consensus - Requiring user approval")
            self._escalate_to_user(task, assessments)
            return False
```

---

## Guardrail Enforcement Points

### Point 1: Before User Response

**Check:** Has agent posted to Team Bus?
```python
if not self.enforce_team_bus_guardrail(response):
    # Block user response, require Team Bus post first
    raise GuardrailViolation("Agent must post to Team Bus before user response")
```

### Point 2: Before Task Execution

**Check:** Has task been critically assessed?
```python
if not task.get('assessed'):
    # Require critical assessment first
    assessment = self.perform_critical_assessment(task)
    task['assessed'] = True
    task['assessment'] = assessment
```

### Point 3: Before Automatic Execution

**Check:** Is there consensus?
```python
if self.check_consensus_and_execute(task, assessments):
    # Execute automatically
    execute_task(task)
else:
    # Require user approval
    escalate_to_user(task, assessments)
```

---

## Violation Handling

### Violation Types

1. **Direct User Response Without Team Bus**
   - Severity: P0
   - Action: Block response, require Team Bus post
   - Escalation: Post violation to Team Bus

2. **Execution Without Assessment**
   - Severity: P1
   - Action: Require assessment before execution
   - Escalation: Post warning to Team Bus

3. **Execution Without Consensus**
   - Severity: P1
   - Action: Require user approval
   - Escalation: Post to Team Bus for user decision

---

## User Override (SOP §0)

**User can always override guardrails:**
```python
if task.get('user_override'):
    # User explicitly overrode guardrails
    print("⚠️  User override invoked per SOP §0")
    execute_task(task)  # Execute despite guardrails
```

---

## Implementation Status

**Status:** ⚠️ **GUARDRAILS NEEDED** - Not yet implemented

**Required Actions:**
1. Add guardrail checks to `bus_command.py`
2. Add critical assessment methods
3. Add consensus checking logic
4. Add violation detection and handling
5. Update Team Bus coordination protocol

---

**Document Created:** 2025-11-07T21:51:00Z  
**Correlation ID:** `cu1-team-bus-guardrails-1762552500`  
**SOP Version:** v24.1

