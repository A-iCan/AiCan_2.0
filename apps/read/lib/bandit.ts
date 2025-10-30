/**
 * Epsilon-Greedy Multi-Armed Bandit for Title/Thumbnail Optimization
 * 
 * Usage:
 *   const bandit = new EpsilonGreedyBandit(0.1); // 10% exploration
 *   
 *   // Pick best title/thumbnail
 *   const selected = bandit.pick(['Title A', 'Title B', 'Title C']);
 *   
 *   // After observing CTR/watch-time, reward the arm
 *   bandit.reward(selected.arm, 0.08); // 8% CTR
 *   
 *   // Persist state
 *   await bandit.save('/path/to/bandit_state.json');
 */

import { promises as fs } from 'fs';
import * as path from 'path';

interface ArmStats {
  pulls: number;
  totalReward: number;
  avgReward: number;
}

export interface BanditState {
  epsilon: number;
  arms: Record<string, ArmStats>;
  totalPulls: number;
  history: Array<{
    ts: string;
    arm: string;
    reward: number;
  }>;
}

export class EpsilonGreedyBandit {
  private epsilon: number;
  private state: BanditState;
  
  constructor(epsilon: number = 0.1, initialState?: BanditState) {
    this.epsilon = epsilon;
    this.state = initialState || {
      epsilon,
      arms: {},
      totalPulls: 0,
      history: []
    };
  }
  
  /**
   * Select an arm using epsilon-greedy strategy
   */
  pick(candidates: string[]): { arm: string; index: number; strategy: 'exploit' | 'explore' } {
    // Initialize arms if needed
    for (const cand of candidates) {
      if (!this.state.arms[cand]) {
        this.state.arms[cand] = { pulls: 0, totalReward: 0, avgReward: 0 };
      }
    }
    
    // Epsilon-greedy: explore with probability epsilon
    const explore = Math.random() < this.epsilon;
    
    let selectedArm: string;
    let strategy: 'exploit' | 'explore';
    
    if (explore) {
      // Explore: random selection
      selectedArm = candidates[Math.floor(Math.random() * candidates.length)];
      strategy = 'explore';
    } else {
      // Exploit: pick arm with highest average reward
      selectedArm = candidates.reduce((best, curr) => {
        const bestStats = this.state.arms[best];
        const currStats = this.state.arms[curr];
        
        // Favor unexplored arms slightly
        if (currStats.pulls === 0) return curr;
        if (bestStats.pulls === 0) return best;
        
        return currStats.avgReward > bestStats.avgReward ? curr : best;
      });
      strategy = 'exploit';
    }
    
    return {
      arm: selectedArm,
      index: candidates.indexOf(selectedArm),
      strategy
    };
  }
  
  /**
   * Reward the selected arm with observed metric (CTR, watch-time, RPM, etc.)
   */
  reward(arm: string, rewardValue: number): void {
    if (!this.state.arms[arm]) {
      this.state.arms[arm] = { pulls: 0, totalReward: 0, avgReward: 0 };
    }
    
    const stats = this.state.arms[arm];
    stats.pulls += 1;
    stats.totalReward += rewardValue;
    stats.avgReward = stats.totalReward / stats.pulls;
    
    this.state.totalPulls += 1;
    
    // Log to history
    this.state.history.push({
      ts: new Date().toISOString(),
      arm,
      reward: rewardValue
    });
    
    // Keep only last 1000 entries to prevent unbounded growth
    if (this.state.history.length > 1000) {
      this.state.history = this.state.history.slice(-1000);
    }
  }
  
  /**
   * Get current state for inspection
   */
  getState(): BanditState {
    return JSON.parse(JSON.stringify(this.state));
  }
  
  /**
   * Get ranked arms by performance
   */
  getRankings(): Array<{ arm: string; avgReward: number; pulls: number; confidence: string }> {
    return Object.entries(this.state.arms)
      .map(([arm, stats]) => ({
        arm,
        avgReward: stats.avgReward,
        pulls: stats.pulls,
        confidence: stats.pulls < 30 ? 'low' : stats.pulls < 100 ? 'medium' : 'high'
      }))
      .sort((a, b) => b.avgReward - a.avgReward);
  }
  
  /**
   * Persist state to file
   */
  async save(filePath: string): Promise<void> {
    await fs.mkdir(path.dirname(filePath), { recursive: true });
    await fs.writeFile(filePath, JSON.stringify(this.state, null, 2));
  }
  
  /**
   * Load state from file
   */
  static async load(filePath: string, epsilon: number = 0.1): Promise<EpsilonGreedyBandit> {
    try {
      const data = await fs.readFile(filePath, 'utf-8');
      const state = JSON.parse(data) as BanditState;
      return new EpsilonGreedyBandit(epsilon, state);
    } catch (err) {
      // File doesn't exist, return new bandit
      return new EpsilonGreedyBandit(epsilon);
    }
  }
}

/**
 * Title/Thumbnail bandit specifically for YouTube monetization
 */
export class YouTubeBandit {
  private titleBandit: EpsilonGreedyBandit;
  private thumbnailBandit: EpsilonGreedyBandit;
  private stateDir: string;
  
  constructor(stateDir: string, epsilon: number = 0.1) {
    this.stateDir = stateDir;
    this.titleBandit = new EpsilonGreedyBandit(epsilon);
    this.thumbnailBandit = new EpsilonGreedyBandit(epsilon);
  }
  
  async init(): Promise<void> {
    this.titleBandit = await EpsilonGreedyBandit.load(
      path.join(this.stateDir, 'title_bandit.json')
    );
    this.thumbnailBandit = await EpsilonGreedyBandit.load(
      path.join(this.stateDir, 'thumbnail_bandit.json')
    );
  }
  
  /**
   * Pick title and thumbnail for a video
   */
  pickMetadata(
    titleCandidates: string[],
    thumbnailCandidates: string[]
  ): {
    selectedTitle: string;
    selectedThumbnail: string;
    titleArm: string;
    thumbnailArm: string;
  } {
    const titlePick = this.titleBandit.pick(titleCandidates);
    const thumbnailPick = this.thumbnailBandit.pick(thumbnailCandidates);
    
    return {
      selectedTitle: titlePick.arm,
      selectedThumbnail: thumbnailPick.arm,
      titleArm: titlePick.arm,
      thumbnailArm: thumbnailPick.arm
    };
  }
  
  /**
   * Reward both title and thumbnail based on observed metrics
   * Uses composite pLTV reward when FF_ENABLE_COMPOSITE_REWARD=true
   */
  async rewardVideo(
    titleArm: string,
    thumbnailArm: string,
    metrics: {
      ctr?: number;
      watchTime?: number;
      avgViewDuration?: number;
      videoLength?: number;
      impressions?: number;
      clicks?: number;
      sentimentScore?: number;
      isDemonetized?: boolean;
      rpm?: number;
    }
  ): Promise<void> {
    // Compute reward based on feature flag
    const useComposite = process.env.FF_ENABLE_COMPOSITE_REWARD === 'true';
    
    let reward: number;
    if (useComposite) {
      // Composite pLTV proxy (CG directive cg-reward-unify-20251029-B)
      const watch_norm = Math.min((metrics.watchTime || 0) / ((metrics.videoLength || 60) * (metrics.impressions || 1)), 1.0);
      const retention = Math.min((metrics.avgViewDuration || 0) / (metrics.videoLength || 60), 1.0);
      const ctr = (metrics.clicks || 0) / (metrics.impressions || 1);
      const sentiment = metrics.sentimentScore || 0.5;
      
      const baseReward = watch_norm * 0.45 + retention * 0.25 + ctr * 0.15 + sentiment * 0.15;
      reward = metrics.isDemonetized ? -1.0 : baseReward;
    } else {
      // Simple fallback (current SHIPPED)
      reward = (metrics.ctr || 0) * 0.6 + ((metrics.watchTime || 0) / 100) * 0.4;
    }
    
    this.titleBandit.reward(titleArm, reward);
    this.thumbnailBandit.reward(thumbnailArm, reward);
    
    // Persist state
    await this.titleBandit.save(path.join(this.stateDir, 'title_bandit.json'));
    await this.thumbnailBandit.save(path.join(this.stateDir, 'thumbnail_bandit.json'));
  }
  
  /**
   * Get current rankings for both
   */
  getRankings(): {
    titles: ReturnType<EpsilonGreedyBandit['getRankings']>;
    thumbnails: ReturnType<EpsilonGreedyBandit['getRankings']>;
  } {
    return {
      titles: this.titleBandit.getRankings(),
      thumbnails: this.thumbnailBandit.getRankings()
    };
  }
}

