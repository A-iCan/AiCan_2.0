// Phase 0 Task 1: Implement GameEngine.ts

export enum Suit {
    Spades, Hearts, Diamonds, Clubs
}

export enum Rank {
    Two, Three, Four, Five, Six, Seven, Eight, Nine, Ten, Jack, Queen, King, Ace
}

export interface Card {
    suit: Suit;
    rank: Rank;
}

export class HandEvaluator {
    // For simplicity, we'll represent hand strength as a number.
    // This is a simplified evaluation for Binh Xap Sam.
    // A more complex implementation would be needed for a full game.
    static getHandStrength(hand: Card[]): number {
        if (hand.length === 3) {
            // 3-card hand evaluation (e.g., three of a kind, pair, high card)
            const ranks = hand.map(c => c.rank);
            const uniqueRanks = new Set(ranks);
            if (uniqueRanks.size === 1) return 300; // Three of a kind
            if (uniqueRanks.size === 2) return 200; // Pair
            return Math.max(...ranks); // High card
        } else if (hand.length === 5) {
            // 5-card hand evaluation (e.g., straight flush, four of a kind, etc.)
            // This is a simplified placeholder.
            const ranks = hand.map(c => c.rank);
            const suits = hand.map(c => c.suit);
            const isFlush = new Set(suits).size === 1;
            const sortedRanks = ranks.sort((a, b) => a - b);
            const isStraight = sortedRanks.every((r, i) => i === 0 || r === sortedRanks[i-1] + 1);

            if (isStraight && isFlush) return 900;
            // Simplified from here on for brevity
            const rankCounts = ranks.reduce((acc, r) => { acc[r] = (acc[r] || 0) + 1; return acc; }, {} as Record<Rank, number>);
            const counts = Object.values(rankCounts);
            if (counts.includes(4)) return 800; // Four of a kind
            if (counts.includes(3) && counts.includes(2)) return 700; // Full house
            if (isFlush) return 600;
            if (isStraight) return 500;
            if (counts.includes(3)) return 400; // Three of a kind
            if (counts.filter(c => c === 2).length === 2) return 300; // Two pair
            if (counts.includes(2)) return 200; // One pair
            return Math.max(...ranks); // High card
        }
        return 0;
    }
}

export class GameEngine {
    private deck: (Card | { type: 'Joker' })[];
    public players: { id: number; hand: Card[] }[];

    constructor() {
        this.deck = [];
        this.players = [];
        this.createDeck();
    }

    private createDeck() {
        const suits = [Suit.Spades, Suit.Hearts, Suit.Diamonds, Suit.Clubs];
        const ranks = [Rank.Two, Rank.Three, Rank.Four, Rank.Five, Rank.Six, Rank.Seven, Rank.Eight, Rank.Nine, Rank.Ten, Rank.Jack, Rank.Queen, Rank.King, Rank.Ace];

        for (const suit of suits) {
            for (const rank of ranks) {
                this.deck.push({ suit, rank });
            }
        }
        this.deck.push({ type: 'Joker' });
        this.deck.push({ type: 'Joker' });
    }

    shuffleDeck() {
        for (let i = this.deck.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [this.deck[i], this.deck[j]] = [this.deck[j], this.deck[i]];
        }
    }

    dealCards(numPlayers: number) {
        this.shuffleDeck();
        this.players = Array.from({ length: numPlayers }, (_, i) => ({ id: i + 1, hand: [] }));

        // In Binh Xap Sam, each player gets 13 cards. 4 players * 13 cards = 52 cards.
        // The 2 jokers are not used in a standard deal.
        const standardDeck = this.deck.filter(c => 'suit' in c) as Card[];

        for (let i = 0; i < 13; i++) {
            for (const player of this.players) {
                if(standardDeck.length > 0) {
                    player.hand.push(standardDeck.pop()!);
                }
            }
        }
    }

    validateHand(playerHand: Card[]): { front: Card[], middle: Card[], back: Card[], isValid: boolean } {
        if (playerHand.length !== 13) {
            throw new Error("Player hand must contain 13 cards.");
        }

        const front = playerHand.slice(0, 3);
        const middle = playerHand.slice(3, 8);
        const back = playerHand.slice(8, 13);

        const frontStrength = HandEvaluator.getHandStrength(front);
        const middleStrength = HandEvaluator.getHandStrength(middle);
        const backStrength = HandEvaluator.getHandStrength(back);

        const isValid = backStrength >= middleStrength && middleStrength >= frontStrength;

        return { front, middle, back, isValid };
    }
}

// Export for use in other modules
export default GameEngine;
