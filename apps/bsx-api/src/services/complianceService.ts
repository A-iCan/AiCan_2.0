// Compliance banner and risk warnings service
// Authority: Standard Operating Procedure v24.1

export interface ComplianceWarning {
  level: "info" | "warning" | "error";
  message: string;
  requiresAcknowledgment: boolean;
}

export interface GeographicRestriction {
  country: string;
  state?: string;
  restriction: "no_licensed_operators" | "agent_only" | "prohibited";
  message: string;
}

export const GEOGRAPHIC_RESTRICTIONS: GeographicRestriction[] = [
  {
    country: "US",
    state: "OR",
    restriction: "no_licensed_operators",
    message: "Oregon does not currently offer regulated online poker. Real-money play requires unregulated agent platforms with high risk."
  },
  {
    country: "US",
    restriction: "no_licensed_operators",
    message: "United States-regulated online poker is only available in licensed states. Oregon is not currently licensed."
  }
];

export function getComplianceWarning(country: string, state?: string): ComplianceWarning | null {
  const restriction = GEOGRAPHIC_RESTRICTIONS.find(
    r => r.country === country && (!r.state || r.state === state)
  );
  
  if (!restriction) {
    return null;
  }
  
  switch (restriction.restriction) {
    case "no_licensed_operators":
      return {
        level: "warning",
        message: `⚠️ ${restriction.message} Real-money play via agent platforms carries high risk. World Poker Deals explicitly states "Guarantee from us: no" and recommends session-only balances with frequent withdrawals.`,
        requiresAcknowledgment: true
      };
    case "agent_only":
      return {
        level: "warning",
        message: "⚠️ Real-money play in this region requires agent-mediated platforms. These are unregulated and carry high risk. Use only documented agents and keep session-only balances.",
        requiresAcknowledgment: true
      };
    case "prohibited":
      return {
        level: "error",
        message: "❌ Real-money online poker is prohibited in this jurisdiction. BSX provides training and strategy tools only.",
        requiresAcknowledgment: false
      };
    default:
      return null;
  }
}

export function getToolBanWarning(): ComplianceWarning {
  return {
    level: "error",
    message: "🚫 Third-party tools (Heads-Up Displays, bots, seating scripts) are strictly banned on IDNPoker/ShenPoker. Violation results in fund confiscation. BSX provides manual entry and strategy advice only, keeping you compliant.",
    requiresAcknowledgment: true
  };
}

export function getAgentRiskWarning(): ComplianceWarning {
  return {
    level: "warning",
    message: "⚠️ Agent-mediated platforms carry high risk. World Poker Deals review (2025) explicitly states 'high level of risk' and 'Guarantee from us: no.' Recommended: session-only balances, micro-test withdrawals, documented agent Service Level Agreements.",
    requiresAcknowledgment: true
  };
}

