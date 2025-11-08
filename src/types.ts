export type Suit = 'H' | 'D' | 'C' | 'S';
export type Rank = 'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K';
export const ALL_RANKS: Rank[] = ['A','2','3','4','5','6','7','8','9','T','J','Q','K'];

export interface Card { rank: Rank; suit: Suit; }

export type Advice = 'HIT' | 'STAND' | 'DOUBLE' | 'SPLIT' | 'SURRENDER' | 'PENDING' | 'INVALID';
export interface HandValue { total: number; soft: boolean; }

export type DealerRule = 'h17' | 's17';
export type PayoutRule = '3:2' | '6:5';

export interface Seat {
  id: string;
  ranks: (Rank | '')[];  // allow 2–8 cards
  advice: Advice;
  isIndexPlay: boolean;
}

export interface TableState {
  // rules
  numberOfDecks: number;
  dealerRule: DealerRule;
  payoutRule: PayoutRule;

  // counting
  runningCount: number;
  cardsOnTable: Card[];     // all seen cards (any seat + dealer + burns)
  uncertainDetections: { rank: Rank; suit: Suit; confidence: number; reasoning?: string }[];
  manualCards: (Card & { id: string; timestamp: number })[];  // manually added cards with tracking

  // players/dealer
  seats: Seat[];
  dealerRank: Rank | '';

  // capture
  captureMode: 'camera' | 'screen';
  isCapturing: boolean;
  isLoading: boolean;
  error: string | null;
  showManualInput: boolean;  // toggle manual input dialog

  // history
  history: { id: string; seatId: string; playerHand: Card[]; dealer: Card; advice: Advice }[];
}

export type Action =
  | { type: 'SET_RULE'; key: 'numberOfDecks' | 'dealerRule' | 'payoutRule'; value: any }
  | { type: 'SET_DEALER'; rank: Rank | '' }
  | { type: 'ADD_SEAT' }
  | { type: 'REMOVE_SEAT'; seatId: string }
  | { type: 'SET_SEAT_CARD'; seatId: string; index: number; rank: Rank | '' }
  | { type: 'ADD_SEAT_CARD_SLOT'; seatId: string }
  | { type: 'REMOVE_SEAT_CARD_SLOT'; seatId: string; index: number }
  | { type: 'SET_CAPTURE_MODE'; mode: 'camera' | 'screen' }
  | { type: 'CAPTURE_START' | 'CAPTURE_STOP' | 'SET_LOADING'; value?: boolean }
  | { type: 'SET_ERROR'; message: string | null }
  | { type: 'RESET_SHOE' }
  | { type: 'PUSH_CARDS'; cards: Card[]; uncertain: TableState['uncertainDetections'] }
  | { type: 'SET_RUNNING_COUNT'; delta: number }
  | { type: 'WRITE_HISTORY'; entry: TableState['history'][number] }
  | { type: 'CLEAR_HISTORY' }
  | { type: 'SYNC_SEAT_ADVICE'; seatId: string; advice: Advice; isIndexPlay: boolean }
  // Manual card input actions
  | { type: 'TOGGLE_MANUAL_INPUT' }
  | { type: 'ADD_MANUAL_CARD'; card: Card }
  | { type: 'REMOVE_MANUAL_CARD'; cardId: string }
  | { type: 'CLEAR_MANUAL_CARDS' }
  | { type: 'CONFIRM_MANUAL_CARDS' };

