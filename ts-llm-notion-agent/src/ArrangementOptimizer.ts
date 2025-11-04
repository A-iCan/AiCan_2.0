// ts-llm-notion-agent/src/ArrangementOptimizer.ts

// Define the basic building blocks for the Binh Xap Xam game.

export interface Card {
  rank: string;
  suit: string;
}

export interface Hand {
  front: Card[];
  middle: Card[];
  back: Card[];
}

export type Strategy = (cards: Card[]) => Hand;

// Ranks and suits for a standard 52-card deck.
const RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A'];
const SUITS = ['c', 'd', 'h', 's'];
const RANK_VALUES: { [key: string]: number } = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
};

// A function to create a standard 52-card deck.
export function createDeck(): Card[] {
  return SUITS.flatMap(suit => RANKS.map(rank => ({ rank, suit })));
}

// A helper function to get the numerical value of a card.
function getCardValue(card: Card): number {
    return RANK_VALUES[card.rank];
}

// A helper function to shuffle an array.
function shuffleArray<T>(array: T[]): T[] {
    const newArr = [...array];
    for (let i = newArr.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [newArr[i], newArr[j]] = [newArr[j], newArr[i]];
    }
    return newArr;
}

// --- Arrangement Strategies ---

// 1. Random Baseline Strategy
export const randomStrategy: Strategy = (cards: Card[]): Hand => {
    const shuffled = shuffleArray(cards);
    return {
        front: shuffled.slice(0, 3),
        middle: shuffled.slice(3, 8),
        back: shuffled.slice(8, 13),
    };
};

// 2. Greedy Strategy (Strongest Cards First)
export const greedyStrategy: Strategy = (cards: Card[]): Hand => {
    const sorted = [...cards].sort((a, b) => getCardValue(b) - getCardValue(a));
    return {
        // Strongest 5 cards in the back
        back: sorted.slice(0, 5),
        // Next 5 strongest in the middle
        middle: sorted.slice(5, 10),
        // Remaining 3 in the front
        front: sorted.slice(10, 13),
    };
};

// 3. Balanced Distribution Strategy
export const balancedStrategy: Strategy = (cards: Card[]): Hand => {
    const sorted = [...cards].sort((a, b) => getCardValue(b) - getCardValue(a));
    const back: Card[] = [];
    const middle: Card[] = [];
    const front: Card[] = [];

    // Deal cards to back, middle, and front to balance strength
    for (let i = 0; i < sorted.length; i++) {
        if (i % 3 === 0 && back.length < 5) {
            back.push(sorted[i]);
        } else if (i % 3 === 1 && middle.length < 5) {
            middle.push(sorted[i]);
        } else if (front.length < 3) {
            front.push(sorted[i]);
        } else if (middle.length < 5) {
            middle.push(sorted[i])
        }
         else {
            back.push(sorted[i]);
        }
    }

    return { front, middle, back };
};
