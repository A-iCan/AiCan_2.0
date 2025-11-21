import { ClosedFaceBaseline, OpenFaceBaseline, ProgressiveRoyalties } from './royalties.js';
import type { Rules } from './types.js';

/**
 * Get the default rules (ClosedFaceBaseline)
 * @returns Default Rules configuration
 */
export function defaultRules(): Rules {
  return ClosedFaceBaseline;
}

/**
 * Load a rule/royalty profile by name
 * @param profile Profile name: 'ClosedFace', 'OpenFace', 'Progressive', or undefined for default
 * @returns Rules configuration for the profile
 */
export function loadProfile(profile?: string | null): Rules {
  switch (profile?.toLowerCase()) {
    case 'openface':
      return OpenFaceBaseline;
    case 'progressive':
      return ProgressiveRoyalties;
    case 'closedface':
    case undefined:
    case null:
    default:
      return ClosedFaceBaseline;
  }
}
