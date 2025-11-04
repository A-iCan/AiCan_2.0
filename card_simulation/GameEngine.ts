// Simulated GameEngine for Binh Xap Xam

// --- Enums and Interfaces ---
export enum Suit { Hearts, Diamonds, Clubs, Spades }
export enum Rank { Two, Three, Four, Five, Six, Seven, Eight, Nine, Ten, Jack, Queen, King, Ace }
export enum HandRank {
  HighCard, Pair, TwoPair, ThreeOfAKind, Straight, Flush, FullHouse, FourOfAKind, StraightFlush,
  // Ranks for 3-card hands
  ThreeCardStraight, ThreeCardFlush, ThreeCardStraightFlush,
}

export interface Card {
  suit: Suit;
  rank: Rank;
}

export interface EvaluatedHand {
  rank: HandRank;
  value: number; // A numeric value for comparison, higher is better
}

// --- Game Engine Class ---
class GameEngine {
  public deck: Card[];

  constructor() {
    this.deck = [];
    for (let suit = 0; suit <= 3; suit++) {
      for (let rank = 0; rank <= 12; rank++) {
        this.deck.push({ suit, rank });
      }
    }
  }

  public deal(): Card[][] {
    const hands: Card[][] = [[], [], [], []];
    for (let i = 0; i < 13; i++) {
      for (let j = 0; j < 4; j++) {
        if (this.deck.length === 0) continue;
        const cardIndex = Math.floor(Math.random() * this.deck.length);
        hands[j].push(this.deck.splice(cardIndex, 1)[0]);
      }
    }
    return hands;
  }

  // --- Core Game Logic ---

  /**
   * Checks if a player's 13-card hand is arranged correctly.
   * Assumes the first 3 cards are the front, next 5 are the middle, and last 5 are the back.
   */
  public checkArrangement(hand: Card[]): boolean {
    if (hand.length !== 13) return false;

    const front = hand.slice(0, 3);
    const middle = hand.slice(3, 8);
    const back = hand.slice(8, 13);

    const frontEval = this.evaluateHand(front);
    const middleEval = this.evaluateHand(middle);
    const backEval = this.evaluateHand(back);

    return backEval.value >= middleEval.value && middleEval.value >= frontEval.value;
  }

  /**
   * Compares two arranged 13-card hands and returns a score.
   * Positive score means player1 wins, negative means player2 wins.
   */
  public compareHands(player1Hand: Card[], player2Hand: Card[]): number {
    let score = 0;

    const p1_front = this.evaluateHand(player1Hand.slice(0, 3));
    const p1_middle = this.evaluateHand(player1Hand.slice(3, 8));
    const p1_back = this.evaluateHand(player1Hand.slice(8, 13));

    const p2_front = this.evaluateHand(player2Hand.slice(0, 3));
    const p2_middle = this.evaluateHand(player2Hand.slice(3, 8));
    const p2_back = this.evaluateHand(player2Hand.slice(8, 13));

    if (p1_front.value > p2_front.value) score++;
    if (p1_front.value < p2_front.value) score--;

    if (p1_middle.value > p2_middle.value) score++;
    if (p1_middle.value < p2_middle.value) score--;

    if (p1_back.value > p2_back.value) score++;
    if (p1_back.value < p2_back.value) score--;

    return score;
  }

  // --- Hand Evaluation Helpers ---

  public evaluateHand(hand: Card[]): EvaluatedHand {
    if (hand.length === 5) {
      return this.evaluate5CardHand(hand);
    }
    if (hand.length === 3) {
      return this.evaluate3CardHand(hand);
    }
    throw new Error("Invalid hand size for evaluation");
  }

  private evaluate5CardHand(hand: Card[]): EvaluatedHand {
    const ranks = hand.map(c => c.rank).sort((a, b) => a - b);
    const suits = hand.map(c => c.suit);
    const isFlush = suits.every(s => s === suits[0]);
    const isStraight = ranks.every((r, i) => i === 0 || r === ranks[i-1] + 1) ||
                       ([Rank.Ace, Rank.Two, Rank.Three, Rank.Four, Rank.Five].every(r => ranks.includes(r))); // A-5 Straight

    // Straight Flush
    if (isStraight && isFlush) {
      return { rank: HandRank.StraightFlush, value: 800 + ranks[4] };
    }

    const rankCounts = this.getRankCounts(ranks);
    const counts = Object.values(rankCounts);

    // Four of a Kind
    if (counts.includes(4)) {
      const fourRank = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 4)!);
      return { rank: HandRank.FourOfAKind, value: 700 + fourRank };
    }

    // Full House
    if (counts.includes(3) && counts.includes(2)) {
      const threeRank = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 3)!);
      return { rank: HandRank.FullHouse, value: 600 + threeRank };
    }

    // Flush
    if (isFlush) {
      let value = 500;
      for (let i = 0; i < 5; i++) value += ranks[4-i] * Math.pow(14, -i-1);
      return { rank: HandRank.Flush, value };
    }

    // Straight
    if (isStraight) {
      return { rank: HandRank.Straight, value: 400 + ranks[4] };
    }

    // Three of a Kind
    if (counts.includes(3)) {
      const threeRank = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 3)!);
      return { rank: HandRank.ThreeOfAKind, value: 300 + threeRank };
    }

    // Two Pair
    if (counts.filter(c => c === 2).length === 2) {
       const pairs = Object.keys(rankCounts).filter(r => rankCounts[r] === 2).map(r => parseInt(r)).sort((a,b)=>b-a);
       const kicker = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 1)!);
       return { rank: HandRank.TwoPair, value: 200 + pairs[0] + pairs[1]/14 + kicker/196 };
    }

    // Pair
    if (counts.includes(2)) {
      const pairRank = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 2)!);
      const kickers = ranks.filter(r => r !== pairRank).sort((a,b)=>b-a);
      let value = 100 + pairRank;
      for (let i=0; i < 3; i++) value += kickers[i] * Math.pow(14, -i-1);
      return { rank: HandRank.Pair, value };
    }

    // High Card
    let value = 0;
    for (let i = 0; i < 5; i++) value += ranks[4-i] * Math.pow(14, -i-1);
    return { rank: HandRank.HighCard, value };
  }

  private evaluate3CardHand(hand: Card[]): EvaluatedHand {
    const ranks = hand.map(c => c.rank).sort((a, b) => a - b);
    const suits = hand.map(c => c.suit);
    const isFlush = suits.every(s => s === suits[0]);
    const isStraight = ranks.every((r, i) => i === 0 || r === ranks[i-1] + 1);

    // 3-Card Straight Flush
    if(isStraight && isFlush) {
        return { rank: HandRank.ThreeCardStraightFlush, value: 50 + ranks[2] }; // Higher than 3 of a kind
    }

    const rankCounts = this.getRankCounts(ranks);

    // Three of a Kind
    if (Object.values(rankCounts).includes(3)) {
      return { rank: HandRank.ThreeOfAKind, value: 40 + ranks[0] };
    }

    // 3-Card Straight
    if(isStraight) {
        return { rank: HandRank.ThreeCardStraight, value: 30 + ranks[2] };
    }

    // 3-Card Flush
    if(isFlush) {
        let value = 20;
        for (let i = 0; i < 3; i++) value += ranks[2-i] * Math.pow(14, -i-1);
        return { rank: HandRank.ThreeCardFlush, value };
    }

    // Pair
    if (Object.values(rankCounts).includes(2)) {
      const pairRank = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 2)!);
      const kicker = parseInt(Object.keys(rankCounts).find(r => rankCounts[r] === 1)!);
      return { rank: HandRank.Pair, value: 10 + pairRank + kicker/14 };
    }

    // High Card
    let value = 0;
    for (let i = 0; i < 3; i++) value += ranks[2-i] * Math.pow(14, -i-1);
    return { rank: HandRank.HighCard, value };
  }

  private getRankCounts(ranks: Rank[]): { [key: number]: number } {
    return ranks.reduce((acc, rank) => {
      acc[rank] = (acc[rank] || 0) + 1;
      return acc;
    }, {} as { [key: number]: number });
  }
}

export default GameEngine;
