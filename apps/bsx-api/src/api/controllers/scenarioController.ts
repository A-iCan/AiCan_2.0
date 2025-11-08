// Scenario controller endpoint
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { getScenarioOfTheDay, SCENARIO_TEMPLATES } from "../../services/scenarioService";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function getScenarioOfTheDayEndpoint(req: Request, res: Response) {
  appendStatusAndCoordination("scenario_of_the_day", "ACK");
  
  const dateParam = req.query.date as string | undefined;
  const date = dateParam ? new Date(dateParam) : undefined;
  
  const scenario = getScenarioOfTheDay(date);
  
  appendStatusAndCoordination("scenario_of_the_day", "COMPLETE", { 
    scenario_id: scenario.id,
    variant: scenario.variant || "standard"
  });
  
  return res.json(scenario);
}

export async function getAllScenarios(req: Request, res: Response) {
  appendStatusAndCoordination("all_scenarios", "ACK");
  
  // Return scenarios (gated for subscribers in production)
  appendStatusAndCoordination("all_scenarios", "COMPLETE", { 
    scenarios_count: SCENARIO_TEMPLATES.length
  });
  
  return res.json({ scenarios: SCENARIO_TEMPLATES });
}

