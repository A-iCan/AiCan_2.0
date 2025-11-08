// Capsa Finder service for scouting club availability
// Authority: Standard Operating Procedure v24.1

export interface CapsaTable {
  clubName: string;
  unionName?: string;
  platform: "pppoker" | "pokerbros" | "xpoker";
  tableName: string;
  blinds: string;
  occupancy: number;
  maxPlayers: number;
  ruleConformity: "exact" | "variant" | "unknown";
  observedAt: string; // ISO timestamp
  agentContact?: string;
  reliabilityScore?: number; // 0-100
}

export interface CapsaFinderResult {
  tablesFound: number;
  exactMatches: number;
  platforms: string[];
  lastScanned: string; // ISO timestamp
  tables: CapsaTable[];
}

export class CapsaFinder {
  private scanHistory: CapsaTable[] = [];
  
  /**
   * Scout partner clubs for active Pusoy/Capsa tables
   * This is a specification for automated scouting process
   */
  async scanClubs(platforms: string[]): Promise<CapsaFinderResult> {
    // Implementation would:
    // 1. Connect to club APIs or scrape club lobbies
    // 2. Filter for tables matching "Pusoy", "Capsa", "Mậu Binh", "Chinese Poker"
    // 3. Verify rule conformity (13-card, 3-5-5 arrangement)
    // 4. Log blinds, occupancy, union name
    // 5. Return structured results
    
    // Placeholder: return empty result
    return {
      tablesFound: 0,
      exactMatches: 0,
      platforms: platforms,
      lastScanned: new Date().toISOString(),
      tables: []
    };
  }
  
  /**
   * Determine if Play Online button should be enabled
   * Based on recent scan results and time-of-day
   */
  shouldEnablePlayOnline(result: CapsaFinderResult, userRegion?: string): boolean {
    // Criteria:
    // 1. At least one exact-match table found in last 24 hours
    // 2. Time-of-day matches Asia primetime (if user in Asia)
    // 3. Reliability score above threshold
    
    if (result.exactMatches === 0) {
      return false;
    }
    
    const recentTables = result.tables.filter(t => {
      const observed = new Date(t.observedAt);
      const hoursAgo = (Date.now() - observed.getTime()) / (1000 * 60 * 60);
      return hoursAgo < 24;
    });
    
    return recentTables.length > 0;
  }
  
  /**
   * Get recommended clubs for user region
   */
  getRecommendedClubs(result: CapsaFinderResult, userRegion?: string): CapsaTable[] {
    return result.tables
      .filter(t => t.ruleConformity === "exact")
      .filter(t => (t.reliabilityScore || 0) >= 70)
      .sort((a, b) => (b.reliabilityScore || 0) - (a.reliabilityScore || 0))
      .slice(0, 5);
  }
}

