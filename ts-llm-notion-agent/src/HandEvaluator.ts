// ts-llm-notion-agent/src/HandEvaluator.ts

export enum Suit {
  Spades, Hearts, Diamonds, Clubs
}

export enum Rank {
  Two, Three, Four, Five, Six, Seven, Eight, Nine, Ten, Jack, Queen, King, Ace
}

export interface Card {
  rank: Rank;
  suit: Suit;
}

export enum HandType {
  HighCard,
  Pair,
  TwoPair,
  ThreeOfAKind,
  Straight,
  Flush,
  FullHouse,
  FourOfAKind,
  StraightFlush
}

export class HandEvaluator {
  public static evaluateHand(hand: Card[]): { handType: HandType; value: number } {
    if (!hand || hand.length === 0 || (!hand.every(c => c))) {
      // Return a default value for invalid hands to prevent crashes.
      return { handType: HandType.HighCard, value: 0 };
    }
    if (hand.length !== 5 && hand.length !== 3) {
      throw new Error("Hand must have 3 or 5 cards");
    }

    const ranks = hand.map(c => c.rank).sort((a, b) => a - b);
    const suits = hand.map(c => c.suit);

    const isFlush = suits.every(s => s === suits[0]);
    const isStraight = ranks.every((rank, i) => i === 0 || rank === ranks[i - 1] + 1) ||
      JSON.stringify(ranks) === JSON.stringify([Rank.Two, Rank.Three, Rank.Four, Rank.Five, Rank.Ace]); // A-2-3-4-5 straight

    if (isStraight && isFlush) {
      return { handType: HandType.StraightFlush, value: this.calculateHandValue(HandType.StraightFlush, ranks) };
    }

    const rankCounts = ranks.reduce((acc, rank) => {
      acc[rank] = (acc[rank] || 0) + 1;
      return acc;
    }, {} as { [key: number]: number });

    const counts = Object.values(rankCounts).sort((a, b) => b - a);
    const uniqueRanks = Object.keys(rankCounts).map(r => parseInt(r)).sort((a, b) => b - a);

    if (counts[0] === 4) {
      return { handType: HandType.FourOfAKind, value: this.calculateHandValue(HandType.FourOfAKind, uniqueRanks) };
    }

    if (counts[0] === 3 && counts[1] === 2) {
      return { handType: HandType.FullHouse, value: this.calculateHandValue(HandType.FullHouse, uniqueRanks) };
    }

    if (isFlush) {
      return { handType: HandType.Flush, value: this.calculateHandValue(HandType.Flush, ranks) };
    }

    if (isStraight) {
      return { handType: HandType.Straight, value: this.calculateHandValue(HandType.Straight, ranks) };
    }

    if (counts[0] === 3) {
      return { handType: HandType.ThreeOfAKind, value: this.calculateHandValue(HandType.ThreeOfAKind, uniqueRanks) };
    }

    if (counts[0] === 2 && counts[1] === 2) {
      return { handType: HandType.TwoPair, value: this.calculateHandValue(HandType.TwoPair, uniqueRanks) };
    }

    if (counts[0] === 2) {
      return { handType: HandType.Pair, value: this.calculateHandValue(HandType.Pair, uniqueRanks) };
    }

    return { handType: HandType.HighCard, value: this.calculateHandValue(HandType.HighCard, ranks) };
  }

  private static calculateHandValue(handType: HandType, ranks: Rank[]): number {
    let value = handType.valueOf() * 1000000;
    for (let i = 0; i < ranks.length; i++) {
      value += ranks[i] * Math.pow(14, ranks.length - 1 - i);
    }
    return value;
  }
}
