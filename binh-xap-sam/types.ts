
export enum InputMode {
  None,
  Camera,
  Screen,
}

export interface Hand {
  cards: string[];
  handType: string;
}

export interface AnalysisResult {
  frontHand: Hand;
  middleHand: Hand;
  backHand: Hand;
  reasoning: string;
}
