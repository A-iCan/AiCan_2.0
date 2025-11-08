// Compliance controller endpoints
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { getComplianceWarning, getToolBanWarning, getAgentRiskWarning } from "../../services/complianceService";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function getComplianceWarnings(req: Request, res: Response) {
  appendStatusAndCoordination("compliance_warnings", "ACK");
  
  const country = req.query.country as string || "US";
  const state = req.query.state as string | undefined;
  
  const warnings = [];
  
  const geoWarning = getComplianceWarning(country, state);
  if (geoWarning) {
    warnings.push(geoWarning);
  }
  
  // Always include tool ban warning for real-money platforms
  warnings.push(getToolBanWarning());
  
  // Always include agent risk warning
  warnings.push(getAgentRiskWarning());
  
  appendStatusAndCoordination("compliance_warnings", "COMPLETE", { 
    warnings_count: warnings.length,
    country,
    state: state || "none"
  });
  
  return res.json({ warnings });
}

