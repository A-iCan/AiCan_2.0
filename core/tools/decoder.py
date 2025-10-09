
# Comprehensive coordination file classifier
# Based on analysis of 243 outcome locks and coordination patterns

KNOWN = {
    # Agent coordination patterns
    'CC_TO_CD': 'COORDINATION',
    'CD_TO_CC': 'COORDINATION',
    'CC_TO_D1': 'COORDINATION',
    'D1_TO_CC': 'COORDINATION',
    'CC_TO_USER': 'COORDINATION',

    # H₀M protocol patterns
    'H0M_': 'H0M',
    'H₀M_': 'H0M',

    # Outcome and decision patterns
    'OUTCOME_LOCK': 'OUTCOME',
    'DECISION_': 'OUTCOME',

    # Truth and validation patterns
    'TRUTH_GATE': 'VALIDATION',
    'TRUTH_SCORE': 'VALIDATION',
    'TAA_': 'VALIDATION',

    # Status and monitoring patterns
    '_STATUS_': 'STATUS',
    'STATUS_': 'STATUS',
    'HEARTBEAT': 'STATUS',
    'HEALTH': 'STATUS',

    # CC operational patterns
    'CC_ACTIVE': 'CC_OPERATION',
    'CC_AUTONOMOUS': 'CC_OPERATION',
    'CC_ASOD': 'CC_OPERATION',
    'CC_CYCLE': 'CC_OPERATION',
    'CC_ORCHESTRATION': 'CC_OPERATION',
    'CC_CONTINUOUS': 'CC_OPERATION',

    # CD operational patterns
    'CD_MISSION': 'CD_OPERATION',
    'CD_FIELD': 'CD_OPERATION',

    # D1 operational patterns
    'D1_MISSION': 'D1_OPERATION',
    'D1_FIELD': 'D1_OPERATION',

    # Assessment and analysis patterns
    'ASSESSMENT': 'ANALYSIS',
    'ANALYSIS': 'ANALYSIS',
    'AUDIT': 'ANALYSIS',
    'RCA': 'ANALYSIS',
    'CRITICAL_': 'ANALYSIS',

    # Pipeline and deployment patterns
    'PIPELINE': 'DEPLOYMENT',
    'DEPLOY': 'DEPLOYMENT',
    'BATCH': 'DEPLOYMENT',

    # Environment and sync patterns
    'ENV_SYNC': 'SYNC',
    'EMBED_SYNC': 'SYNC',
    'SYNC_': 'SYNC',

    # Resource and CPU patterns
    'CPU_': 'RESOURCE',
    'MEMORY_': 'RESOURCE',
    'RESOURCE_': 'RESOURCE',
    'RECOVERY': 'RESOURCE',

    # Experiment and test patterns
    'EXPERIMENT': 'EXPERIMENT',
    'TEST_': 'EXPERIMENT',

    # Agent registry and tracking
    'AGENT_': 'REGISTRY',
    'REGISTRY': 'REGISTRY',

    # Commitment and delegation patterns
    'COMMITMENT': 'DELEGATION',
    'DELEGATION': 'DELEGATION',
    'MISSION': 'DELEGATION',

    # Cross-agent coordination patterns (from FAIL analysis)
    'INTEGRATED_': 'INTEGRATION',
    'SYNTHESIS': 'INTEGRATION',
    'UNIFIED_': 'INTEGRATION',
    'CONSENSUS': 'INTEGRATION',
    'MESH': 'INTEGRATION',

    # Session and state patterns
    'SESSION_': 'SESSION',
    '_COMPLETE': 'SESSION',
    'VERIFIED_': 'STATE',
    'STATE_': 'STATE',

    # Protocol and SOP patterns
    'MASTER_SOP': 'PROTOCOL',
    'SOP_': 'PROTOCOL',
    'PROTOCOL_': 'PROTOCOL',

    # Urgent and priority patterns
    'URGENT': 'PRIORITY',
    '_URGENT_': 'PRIORITY',

    # Research and development patterns
    'RESEARCH': 'RESEARCH',
    '_30H_': 'RESEARCH',
    'AUTONOMY': 'RESEARCH',

    # Technical optimization patterns
    'GC_': 'OPTIMIZATION',
    'TUNING': 'OPTIMIZATION',
    'RECOMMENDATIONS': 'OPTIMIZATION',

    # Monitoring and observation patterns
    '_MONITOR_': 'MONITORING',
    'MONITOR_': 'MONITORING',
    'AUTONOMOUS_MONITOR': 'MONITORING',

    # Inter-pane communication patterns
    'P1_TO_': 'PANE_COMM',
    'P2_TO_': 'PANE_COMM',
    'D1_TO_P1': 'PANE_COMM',
    '_TO_D1': 'PANE_COMM',
    '_TO_P1': 'PANE_COMM',
    '_TO_P2': 'PANE_COMM',

    # CD-specific patterns (from FAIL analysis)
    'CD_TO_': 'CD_COMM',
    '_TO_SCIENTIST': 'CD_COMM',
    '_TO_GUARDIAN': 'CD_COMM',
    'CD_TASK_': 'CD_OPERATION',
    'CD_BOTTLENECK': 'CD_OPERATION',
    'CD_WORKSTREAM': 'CD_OPERATION',
    'CD_VIOLATION': 'CD_OPERATION',
    'CD_AUTONOMOUS_REPORT': 'CD_OPERATION',

    # Field agent patterns
    'FIELD_AGENTS_': 'FIELD',
    '_MLP': 'FIELD',
    'MLP_': 'FIELD',

    # User interaction patterns
    'USER_INPUT': 'USER_INTERACTION',
    'TERMINAL_PROFILE': 'USER_INTERACTION',

    # Alert and notification patterns
    '_ALERT': 'ALERT',
    'ALERT_': 'ALERT',

    # Workflow patterns
    'MIGRATION': 'WORKFLOW',
    'GUIDE': 'WORKFLOW',
    'DELIVERY': 'WORKFLOW',
    'RESTORE': 'WORKFLOW',
    'CLEANUP': 'WORKFLOW',

    # Timestamp-based outcome locks (common pattern)
    '_17597': 'OUTCOME',  # Unix timestamp pattern
    '_LOCK_': 'OUTCOME',
    'RELAYV': 'OUTCOME'
}

def classify(name: str) -> str:
    """Classify coordination file by name pattern

    Returns classification type or 'UNKNOWN' if no pattern matches.
    Prioritizes longest pattern match for accuracy.
    """
    # Sort patterns by length (longest first) for most specific match
    sorted_patterns = sorted(KNOWN.items(), key=lambda x: len(x[0]), reverse=True)

    for pattern, category in sorted_patterns:
        if pattern in name:
            return category

    return 'UNKNOWN'
