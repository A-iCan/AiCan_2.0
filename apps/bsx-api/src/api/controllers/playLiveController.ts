// Play Live controller endpoint
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { getRecommendedPlatforms, generatePlayLiveLink } from "../../services/playLiveIntegration";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function getPlayLiveOptions(req: Request, res: Response) {
  appendStatusAndCoordination("play_live_options", "ACK");
  
  const userAgent = req.headers["user-agent"];
  const handHash = req.query.hand_hash as string | undefined;
  
  const platforms = getRecommendedPlatforms(userAgent);
  const options = platforms.map(p => ({
    name: p.name,
    platform: p.platform,
    alignment: p.alignment,
    riskLevel: p.riskLevel,
    link: generatePlayLiveLink(p, handHash),
    description: p.description
  }));
  
  appendStatusAndCoordination("play_live_options", "COMPLETE", { 
    platforms_returned: options.length,
    user_platform: userAgent?.includes("iPhone") ? "ios" : userAgent?.includes("Android") ? "android" : "unknown"
  });
  
  return res.json({ 
    platforms: options,
    note: "These are social/free applications with exact rules match. For real-money play, consult legal counsel regarding your jurisdiction."
  });
}

