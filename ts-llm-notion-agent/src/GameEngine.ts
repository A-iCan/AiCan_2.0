export enum Suit {
  Hearts,
  Diamonds,
  Clubs,
  Spades,
  Joker,
}

export enum Rank {
  Two,
  Three,
  Four,
  Five,
  Six,
  Seven,
  Eight,
  Nine,
  Ten,
  Jack,
  Queen,
  King,
  Ace,
  Joker,
}

export interface Card {
  suit: Suit;
  rank: Rank;
}

export class Deck {
  private cards: Card[] = [];

  constructor() {
    this.initialize();
  }

  private initialize(): void {
    const suits = [Suit.Hearts, Suit.Diamonds, Suit.Clubs, Suit.Spades];
    const ranks = [
      Rank.Two,
      Rank.Three,
      Rank.Four,
      Rank.Five,
      Rank.Six,
      Rank.Seven,
      Rank.Eight,
      Rank.Nine,
      Rank.Ten,
      Rank.Jack,
      Rank.Queen,
      Rank.King,
      Rank.Ace,
    ];

    for (const suit of suits) {
      for (const rank of ranks) {
        this.cards.push({ suit, rank });
      }
    }

    this.cards.push({ suit: Suit.Joker, rank: Rank.Joker });
    this.cards.push({ suit: Suit.Joker, rank: Rank.Joker });
  }

  public shuffle(): void {
    for (let i = this.cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.cards[i], this.cards[j]] = [this.cards[j], this.cards[i]];
    }
  }

  public draw(): Card | undefined {
    return this.cards.pop();
  }

  public getCards(): Card[] {
    return this.cards;
  }
}

export interface PlayerHand {
  front: Card[];
  middle: Card[];
  back: Card[];
}

export class GameEngine {
  private deck: Deck;
  private players: Card[][];

  constructor() {
    this.deck = new Deck();
    this.players = [];
  }

  public deal(): void {
    this.deck.shuffle();
    const numPlayers = 4;
    const cardsPerPlayer = 13;
    this.players = Array.from({ length: numPlayers }, () => []);

    for (let i = 0; i < cardsPerPlayer; i++) {
      for (let j = 0; j < numPlayers; j++) {
        const card = this.deck.draw();
        if (card) {
          this.players[j].push(card);
        }
      }
    }
  }

  public getPlayers(): Card[][] {
    return this.players;
  }

  public isHandValid(hand: PlayerHand): boolean {
    if (hand.front.length !== 3 || hand.middle.length !== 5 || hand.back.length !== 5) {
      return false;
    }

    const backBeatsMiddle = HandEvaluator.compare(hand.back, hand.middle) >= 0;
    const middleBeatsFront = HandEvaluator.compare(hand.middle, hand.front) >= 0;

    return backBeatsMiddle && middleBeatsFront;
  }
}

export enum HandRank {
  HighCard,
  Pair,
  TwoPair,
  ThreeOfAKind,
  Straight,
  Flush,
  FullHouse,
  FourOfAKind,
  StraightFlush,
}

export class HandEvaluator {
  private static getRankCounts(hand: Card[]): { [key: number]: number } {
    return hand.reduce((acc, card) => {
        acc[card.rank] = (acc[card.rank] || 0) + 1;
        return acc;
    }, {} as { [key: number]: number });
  }

  private static getRanks(hand: Card[]): Rank[] {
    return hand.map(card => card.rank).sort((a, b) => a - b);
  }

  public static evaluate(hand: Card[]): HandRank {
    if (hand.length === 5) {
      return this.evaluate5CardHand(hand);
    }
    if (hand.length === 3) {
      return this.evaluate3CardHand(hand);
    }
    return HandRank.HighCard;
  }

  private static evaluate5CardHand(hand: Card[]): HandRank {
    const ranks = this.getRanks(hand);
    const suits = hand.map(card => card.suit);
    const isFlush = suits.every(suit => suit === suits[0]);
    const isStraight = ranks.every((rank, i) => i === 0 || rank === ranks[i - 1] + 1) ||
      (ranks[0] === Rank.Two && ranks[1] === Rank.Three && ranks[2] === Rank.Four && ranks[3] === Rank.Five && ranks[4] === Rank.Ace);

    if (isStraight && isFlush) return HandRank.StraightFlush;

    const rankCounts = ranks.reduce((acc, rank) => {
      acc[rank] = (acc[rank] || 0) + 1;
      return acc;
    }, {} as { [key: number]: number });
    const counts = Object.values(rankCounts).sort((a, b) => b - a);

    if (counts[0] === 4) return HandRank.FourOfAKind;
    if (counts[0] === 3 && counts[1] === 2) return HandRank.FullHouse;
    if (isFlush) return HandRank.Flush;
    if (isStraight) return HandRank.Straight;
    if (counts[0] === 3) return HandRank.ThreeOfAKind;
    if (counts[0] === 2 && counts[1] === 2) return HandRank.TwoPair;
    if (counts[0] === 2) return HandRank.Pair;

    return HandRank.HighCard;
  }

  private static evaluate3CardHand(hand: Card[]): HandRank {
    const ranks = this.getRanks(hand);
    if (ranks[0] === ranks[1] && ranks[1] === ranks[2]) return HandRank.ThreeOfAKind;
    if (ranks[0] === ranks[1] || ranks[1] === ranks[2]) return HandRank.Pair;
    return HandRank.HighCard;
  }

  public static compare(handA: Card[], handB: Card[]): number {
    const rankA = this.evaluate(handA);
    const rankB = this.evaluate(handB);

    if (rankA > rankB) return 1;
    if (rankA < rankB) return -1;

    const rankCountsA = this.getRankCounts(handA);
    const rankCountsB = this.getRankCounts(handB);

    const getGroups = (counts: { [key: number]: number }, size: number) =>
      Object.entries(counts)
        .filter(([, count]) => count === size)
        .map(([rank]) => parseInt(rank))
        .sort((a, b) => b - a);

    const compareGroups = (groupsA: number[], groupsB: number[]): number => {
      for (let i = 0; i < groupsA.length; i++) {
        if (groupsA[i] > groupsB[i]) return 1;
        if (groupsA[i] < groupsB[i]) return -1;
      }
      return 0;
    };

    switch (rankA) {
      case HandRank.StraightFlush:
      case HandRank.Straight: {
        const ranksA = this.getRanks(handA);
        const ranksB = this.getRanks(handB);
        const isAceLowA = ranksA[0] === Rank.Two && ranksA[1] === Rank.Three && ranksA[2] === Rank.Four && ranksA[3] === Rank.Five && ranksA[4] === Rank.Ace;
        const isAceLowB = ranksB[0] === Rank.Two && ranksB[1] === Rank.Three && ranksB[2] === Rank.Four && ranksB[3] === Rank.Five && ranksB[4] === Rank.Ace;

        const highCardA = isAceLowA ? Rank.Five : ranksA[ranksA.length - 1];
        const highCardB = isAceLowB ? Rank.Five : ranksB[ranksB.length - 1];

        if (highCardA > highCardB) return 1;
        if (highCardA < highCardB) return -1;
        return 0;
      }
      case HandRank.Flush:
      case HandRank.HighCard:
        return compareGroups(this.getRanks(handA).reverse(), this.getRanks(handB).reverse());

      case HandRank.FourOfAKind: {
        const quadA = getGroups(rankCountsA, 4)[0];
        const quadB = getGroups(rankCountsB, 4)[0];
        if (quadA !== quadB) return quadA > quadB ? 1 : -1;
        const kickerA = getGroups(rankCountsA, 1);
        const kickerB = getGroups(rankCountsB, 1);
        return compareGroups(kickerA, kickerB);
      }

      case HandRank.FullHouse: {
        const threeA = getGroups(rankCountsA, 3)[0];
        const threeB = getGroups(rankCountsB, 3)[0];
        if (threeA !== threeB) return threeA > threeB ? 1 : -1;
        const pairA = getGroups(rankCountsA, 2)[0];
        const pairB = getGroups(rankCountsB, 2)[0];
        return pairA > pairB ? 1 : -1;
      }

      case HandRank.ThreeOfAKind: {
        const threeA = getGroups(rankCountsA, 3)[0];
        const threeB = getGroups(rankCountsB, 3)[0];
        if (threeA !== threeB) return threeA > threeB ? 1 : -1;
        const kickersA = getGroups(rankCountsA, 1);
        const kickersB = getGroups(rankCountsB, 1);
        return compareGroups(kickersA, kickersB);
      }

      case HandRank.TwoPair: {
        const pairsA = getGroups(rankCountsA, 2);
        const pairsB = getGroups(rankCountsB, 2);
        const comparison = compareGroups(pairsA, pairsB);
        if (comparison !== 0) return comparison;
        const kickersA = getGroups(rankCountsA, 1);
        const kickersB = getGroups(rankCountsB, 1);
        return compareGroups(kickersA, kickersB);
      }

      case HandRank.Pair: {
        const pairA = getGroups(rankCountsA, 2)[0];
        const pairB = getGroups(rankCountsB, 2)[0];
        if (pairA !== pairB) return pairA > pairB ? 1 : -1;
        const kickersA = getGroups(rankCountsA, 1);
        const kickersB = getGroups(rankCountsB, 1);
        return compareGroups(kickersA, kickersB);
      }
    }
    return 0;
  }
}
