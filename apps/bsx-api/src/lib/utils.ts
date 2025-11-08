// Utility functions
// Authority: Standard Operating Procedure v24.1

import { createHash } from 'crypto';
import { Card } from './validate';

// Generate canonical key for caching
export function canonicalKey(...parts: (string | string[] | Card[] | Record<string, any>)[]): string {
  const normalized = parts
    .map(p => {
      if (Array.isArray(p)) {
        if (p.length > 0 && typeof p[0] === 'object' && 'rank' in p[0]) {
          // Card array
          return (p as Card[]).map(c => `${c.rank}${c.suit}`).sort().join(',');
        }
        return p.sort().join(',');
      }
      if (typeof p === 'object') {
        return JSON.stringify(p);
      }
      return String(p);
    })
    .join('|');
  
  return createHash('sha256')
    .update(normalized)
    .digest('hex')
    .substring(0, 16);
}

