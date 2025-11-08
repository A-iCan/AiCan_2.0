// Opponent profile service
// Authority: Standard Operating Procedure v24.1

import { OpponentProfile } from '../types';

// In-memory store (replace with database in production)
const profiles: Map<string, OpponentProfile> = new Map();

export async function getOpponentProfile(id: string): Promise<OpponentProfile | null> {
  return profiles.get(id) || null;
}

export async function updateOpponentProfile(profile: OpponentProfile): Promise<OpponentProfile> {
  profile.updated_at = new Date().toISOString();
  profiles.set(profile.id, profile);
  return profile;
}

// Initialize default profiles
export function initializeDefaultProfiles(): void {
  profiles.set('default-random', {
    id: 'default-random',
    style: 'random',
    params: { split_pair_bias: 0.5, royalty_chase_bias: 0.3 },
    updated_at: new Date().toISOString()
  });
  
  profiles.set('default-tight', {
    id: 'default-tight',
    style: 'tight',
    params: { split_pair_bias: 0.7, royalty_chase_bias: 0.2 },
    updated_at: new Date().toISOString()
  });
  
  profiles.set('default-loose', {
    id: 'default-loose',
    style: 'loose',
    params: { split_pair_bias: 0.3, royalty_chase_bias: 0.5 },
    updated_at: new Date().toISOString()
  });
}

