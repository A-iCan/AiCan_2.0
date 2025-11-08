// Play Live integration service
// Authority: Standard Operating Procedure v24.1

export interface PlayLivePlatform {
  name: string;
  platform: "ios" | "android" | "web";
  alignment: "exact" | "variant";
  riskLevel: "zero" | "low" | "high";
  link: string;
  description: string;
}

export const PLAY_LIVE_PLATFORMS: PlayLivePlatform[] = [
  {
    name: "ZingPlay Pusoy",
    platform: "ios",
    alignment: "exact",
    riskLevel: "zero",
    link: "https://apps.apple.com/us/app/pusoy-zingplay-chinese-poker/id1636802011",
    description: "Thirteen cards arranged three-five-five, exact BSX rules match"
  },
  {
    name: "Four of a Kind Capsa Susun",
    platform: "android",
    alignment: "exact",
    riskLevel: "zero",
    link: "https://apkfab.com/four-of-a-kind-capsa-susun-pusoy-chinese-poker/com.cardgameasia.FourOfAKind",
    description: "Classic three-five-five arrangement with foul condition"
  },
  {
    name: "Mậu Binh KK",
    platform: "android",
    alignment: "exact",
    riskLevel: "zero",
    link: "https://apkpure.com/vn/chinese-poker-offline-kk-pusoy/com.redkoda.chinesepokermultiplayernew",
    description: "Vietnamese rules with binh lủng (foul) semantics"
  }
];

export function getRecommendedPlatforms(userAgent?: string): PlayLivePlatform[] {
  // Filter by platform if user agent detected
  if (userAgent?.includes("iPhone") || userAgent?.includes("iPad")) {
    return PLAY_LIVE_PLATFORMS.filter(p => p.platform === "ios" && p.riskLevel === "zero");
  }
  if (userAgent?.includes("Android")) {
    return PLAY_LIVE_PLATFORMS.filter(p => p.platform === "android" && p.riskLevel === "zero");
  }
  
  // Default: return all zero-risk platforms
  return PLAY_LIVE_PLATFORMS.filter(p => p.riskLevel === "zero");
}

export function generatePlayLiveLink(platform: PlayLivePlatform, handHash?: string): string {
  // Add Uniform Resource Locator tracking parameters
  const params = new URLSearchParams({
    utm_source: "bsx-api",
    utm_medium: "play-live",
    utm_campaign: "practice",
    ...(handHash && { hand_hash: handHash })
  });
  
  return `${platform.link}?${params.toString()}`;
}

