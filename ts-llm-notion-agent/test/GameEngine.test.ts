import { describe, it, expect } from '@jest/globals';
import { GameEngine, PlayerHand, Card, Suit, Rank, HandEvaluator, HandRank } from '../src/GameEngine';

describe('GameEngine', () => {
  it('should be defined', () => {
    expect(GameEngine).toBeDefined();
  });

  it('should deal 13 cards to 4 players', () => {
    const game = new GameEngine();
    game.deal();
    const players = game.getPlayers();
    expect(players.length).toBe(4);
    players.forEach(playerHand => {
      expect(playerHand.length).toBe(13);
    });
  });

  describe('isHandValid', () => {
    const game = new GameEngine();

    it('should return true for a valid hand arrangement', () => {
      const hand: PlayerHand = {
        front: [
          { suit: Suit.Hearts, rank: Rank.Two },
          { suit: Suit.Diamonds, rank: Rank.Two },
          { suit: Suit.Clubs, rank: Rank.Three },
        ], // Pair
        middle: [
          { suit: Suit.Hearts, rank: Rank.Four },
          { suit: Suit.Diamonds, rank: Rank.Four },
          { suit: Suit.Clubs, rank: Rank.Four },
          { suit: Suit.Spades, rank: Rank.Five },
          { suit: Suit.Hearts, rank: Rank.Six },
        ], // Three of a kind
        back: [
          { suit: Suit.Hearts, rank: Rank.Ace },
          { suit: Suit.Hearts, rank: Rank.King },
          { suit: Suit.Hearts, rank: Rank.Queen },
          { suit: Suit.Hearts, rank: Rank.Jack },
          { suit: Suit.Hearts, rank: Rank.Nine },
        ], // Flush
      };
      expect(game.isHandValid(hand)).toBe(true);
    });

    it('should return false when middle hand is stronger than back hand', () => {
      const hand: PlayerHand = {
        front: [
          { suit: Suit.Hearts, rank: Rank.Two },
          { suit: Suit.Diamonds, rank: Rank.Two },
          { suit: Suit.Clubs, rank: Rank.Three },
        ], // Pair
        middle: [
          { suit: Suit.Hearts, rank: Rank.Ace },
          { suit: Suit.Hearts, rank: Rank.King },
          { suit: Suit.Hearts, rank: Rank.Queen },
          { suit: Suit.Hearts, rank: Rank.Jack },
          { suit: Suit.Hearts, rank: Rank.Nine },
        ], // Flush
        back: [
          { suit: Suit.Hearts, rank: Rank.Four },
          { suit: Suit.Diamonds, rank: Rank.Four },
          { suit: Suit.Clubs, rank: Rank.Four },
          { suit: Suit.Spades, rank: Rank.Five },
          { suit: Suit.Hearts, rank: Rank.Six },
        ], // Three of a kind
      };
      expect(game.isHandValid(hand)).toBe(false);
    });

    it('should return false when front hand is stronger than middle hand', () => {
        const hand: PlayerHand = {
            front: [
                { suit: Suit.Hearts, rank: Rank.Four },
                { suit: Suit.Diamonds, rank: Rank.Four },
                { suit: Suit.Clubs, rank: Rank.Four },
            ], // Three of a kind
            middle: [
                { suit: Suit.Hearts, rank: Rank.Two },
                { suit: Suit.Diamonds, rank: Rank.Two },
                { suit: Suit.Clubs, rank: Rank.Three },
                { suit: Suit.Spades, rank: Rank.Five },
                { suit: Suit.Hearts, rank: Rank.Six },
            ], // Pair
            back: [
              { suit: Suit.Hearts, rank: Rank.Ace },
              { suit: Suit.Hearts, rank: Rank.King },
              { suit: Suit.Hearts, rank: Rank.Queen },
              { suit: Suit.Hearts, rank: Rank.Jack },
              { suit: Suit.Hearts, rank: Rank.Nine },
            ], // Flush
          };
          expect(game.isHandValid(hand)).toBe(false);
    });
  });
});

describe('HandEvaluator', () => {
    it('should evaluate high card', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Four },
            { suit: Suit.Clubs, rank: Rank.Six },
            { suit: Suit.Spades, rank: Rank.Eight },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.HighCard);
    });

    it('should evaluate a pair', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Six },
            { suit: Suit.Spades, rank: Rank.Eight },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.Pair);
    });

    it('should evaluate two pair', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Six },
            { suit: Suit.Spades, rank: Rank.Six },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.TwoPair);
    });

    it('should evaluate three of a kind', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Eight },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.ThreeOfAKind);
    });

    it('should evaluate a straight', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Three },
            { suit: Suit.Clubs, rank: Rank.Four },
            { suit: Suit.Spades, rank: Rank.Five },
            { suit: Suit.Hearts, rank: Rank.Six },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.Straight);
    });

    it('should evaluate a flush', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Four },
            { suit: Suit.Hearts, rank: Rank.Six },
            { suit: Suit.Hearts, rank: Rank.Eight },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.Flush);
    });

    it('should evaluate a full house', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Six },
            { suit: Suit.Spades, rank: Rank.Six },
            { suit: Suit.Hearts, rank: Rank.Six },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.FullHouse);
    });

    it('should evaluate four of a kind', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.FourOfAKind);
    });

    it('should evaluate a straight flush', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Three },
            { suit: Suit.Hearts, rank: Rank.Four },
            { suit: Suit.Hearts, rank: Rank.Five },
            { suit: Suit.Hearts, rank: Rank.Six },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.StraightFlush);
    });

    it('should evaluate a 3-card pair', () => {
        const hand: Card[] = [
          { suit: Suit.Hearts, rank: Rank.Ace },
          { suit: Suit.Diamonds, rank: Rank.Ace },
          { suit: Suit.Clubs, rank: Rank.King },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.Pair);
      });

    it('should evaluate a 3-card three of a kind', () => {
        const hand: Card[] = [
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Ace },
        ];
        expect(HandEvaluator.evaluate(hand)).toBe(HandRank.ThreeOfAKind);
    });
});

describe('HandEvaluator.compare', () => {
    it('should correctly compare two pairs with different high pairs', () => {
        const handA: Card[] = [ // Aces and Twos
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        const handB: Card[] = [ // Kings and Queens
            { suit: Suit.Hearts, rank: Rank.King },
            { suit: Suit.Diamonds, rank: Rank.King },
            { suit: Suit.Clubs, rank: Rank.Queen },
            { suit: Suit.Spades, rank: Rank.Queen },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.compare(handA, handB)).toBe(1);
    });

    it('should correctly compare two pairs with same high pair but different low pair', () => {
        const handA: Card[] = [ // Aces and Fours
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Four },
            { suit: Suit.Spades, rank: Rank.Four },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        const handB: Card[] = [ // Aces and Twos
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.compare(handA, handB)).toBe(1);
    });

    it('should correctly compare two pairs with same pairs but different kicker', () => {
        const handA: Card[] = [ // Aces and Twos, King kicker
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.King },
        ];
        const handB: Card[] = [ // Aces and Twos, Ten kicker
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Two },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Ten },
        ];
        expect(HandEvaluator.compare(handA, handB)).toBe(1);
    });

    it('should correctly compare two full houses', () => {
        const handA: Card[] = [ // Aces full of Twos
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Ace },
            { suit: Suit.Clubs, rank: Rank.Ace },
            { suit: Suit.Spades, rank: Rank.Two },
            { suit: Suit.Hearts, rank: Rank.Two },
        ];
        const handB: Card[] = [ // Kings full of Queens
            { suit: Suit.Hearts, rank: Rank.King },
            { suit: Suit.Diamonds, rank: Rank.King },
            { suit: Suit.Clubs, rank: Rank.King },
            { suit: Suit.Spades, rank: Rank.Queen },
            { suit: Suit.Hearts, rank: Rank.Queen },
        ];
        expect(HandEvaluator.compare(handA, handB)).toBe(1);
    });

    it('should correctly compare two straights', () => {
        const handA: Card[] = [ // 6-high straight
            { suit: Suit.Hearts, rank: Rank.Two },
            { suit: Suit.Diamonds, rank: Rank.Three },
            { suit: Suit.Clubs, rank: Rank.Four },
            { suit: Suit.Spades, rank: Rank.Five },
            { suit: Suit.Hearts, rank: Rank.Six },
        ];
        const handB: Card[] = [ // 5-high straight
            { suit: Suit.Hearts, rank: Rank.Ace },
            { suit: Suit.Diamonds, rank: Rank.Two },
            { suit: Suit.Clubs, rank: Rank.Three },
            { suit: Suit.Spades, rank: Rank.Four },
            { suit: Suit.Hearts, rank: Rank.Five },
        ];
        expect(HandEvaluator.compare(handA, handB)).toBe(1);
    });
});
