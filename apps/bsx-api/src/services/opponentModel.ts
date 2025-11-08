// Opponent profile model
// Authority: Standard Operating Procedure v24.1

export type OpponentStyle = "random"|"tight"|"loose";

export interface OpponentProfile { 
  id: string; 
  style: OpponentStyle; 
  notes?: string;
}

const store = new Map<string, OpponentProfile>();

export function getOpponent(id: string): OpponentProfile {
  return store.get(id) ?? { id, style: "random" };
}

export function updateOpponent(id: string, delta: Partial<OpponentProfile>): OpponentProfile {
  const cur = getOpponent(id);
  const next = { ...cur, ...delta, id };
  store.set(id, next);
  return next;
}

