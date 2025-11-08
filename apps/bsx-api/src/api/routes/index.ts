// Application Programming Interface routes
// Authority: Standard Operating Procedure v24.1

import { Router } from "express";
import { arrange } from "../controllers/arrangeController";
import { simulate } from "../controllers/simulateController";
import { getProfile, updateProfile } from "../controllers/opponentController";
import { getPlayLiveOptions } from "../controllers/playLiveController";
import { getScenarioOfTheDayEndpoint, getAllScenarios } from "../controllers/scenarioController";
import { getComplianceWarnings } from "../controllers/complianceController";
import { scanCapsaTables, getPlayOnlineStatus } from "../controllers/capsaFinderController";
import { quotaGate } from "../middleware/quotaGate";
import { validateBody } from "../middleware/validateBody";

const router = Router();

// Manual entry -> candidate arrangements
router.post("/arrange", quotaGate("gemini_2_5_pro"), validateBody(["cards"]), arrange);

// Monte Carlo estimate of best candidate versus sampled opponents
router.post("/simulate", quotaGate("jules_tasks"), validateBody(["cards","candidate"]), simulate);

// Opponent priors
router.get("/opponent/:id", quotaGate("claude_haiku_4_5"), getProfile);
router.post("/opponent/update", quotaGate("claude_haiku_4_5"), validateBody(["id","delta"]), updateProfile);

// Play Live integration (social applications only)
router.get("/play-live", quotaGate("claude_haiku_4_5"), getPlayLiveOptions);

// Scenario-of-the-Day (gated for subscribers)
router.get("/scenario/today", quotaGate("claude_haiku_4_5"), getScenarioOfTheDayEndpoint);
router.get("/scenario/all", quotaGate("claude_haiku_4_5"), getAllScenarios);

// Compliance and risk warnings
router.get("/compliance/warnings", quotaGate("claude_haiku_4_5"), getComplianceWarnings);

// Capsa Finder (club scouting)
router.get("/capsa-finder/scan", quotaGate("jules_tasks"), scanCapsaTables);
router.get("/capsa-finder/play-online-status", quotaGate("claude_haiku_4_5"), getPlayOnlineStatus);

export default router;

