// Capsa Finder controller endpoint
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { CapsaFinder } from "../../services/capsaFinder";
import { appendStatusAndCoordination } from "../../infra/bus";

const finder = new CapsaFinder();

export async function scanCapsaTables(req: Request, res: Response) {
  appendStatusAndCoordination("capsa_finder_scan", "ACK");
  
  const platforms = (req.query.platforms as string)?.split(",") || ["pppoker", "pokerbros", "xpoker"];
  
  const result = await finder.scanClubs(platforms);
  
  appendStatusAndCoordination("capsa_finder_scan", "COMPLETE", { 
    tables_found: result.tablesFound,
    exact_matches: result.exactMatches,
    platforms_scanned: platforms.length
  });
  
  return res.json(result);
}

export async function getPlayOnlineStatus(req: Request, res: Response) {
  appendStatusAndCoordination("play_online_status", "ACK");
  
  const platforms = (req.query.platforms as string)?.split(",") || ["pppoker", "pokerbros", "xpoker"];
  const userRegion = req.query.region as string | undefined;
  
  const result = await finder.scanClubs(platforms);
  const enabled = finder.shouldEnablePlayOnline(result, userRegion);
  const recommended = finder.getRecommendedClubs(result, userRegion);
  
  appendStatusAndCoordination("play_online_status", "COMPLETE", { 
    enabled,
    recommended_clubs: recommended.length
  });
  
  return res.json({
    enabled,
    recommendedClubs: recommended,
    lastScanned: result.lastScanned,
    note: enabled 
      ? "Classic Chinese Poker tables available. Use only documented agents and keep session-only balances."
      : "No verified classic Chinese Poker tables currently available. Check back during Asia primetime hours."
  });
}

