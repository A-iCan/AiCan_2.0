// ts-llm-notion-agent/test/Binh.test.ts

import { HandEvaluator, HandType, Rank, Suit } from '../src/HandEvaluator';
import { GameEngine } from '../src/GameEngine';

describe('Binh Xap Xam Hand Evaluator', () => {
  it('should correctly identify a straight flush', () => {
    const hand = [
      { rank: Rank.Two, suit: Suit.Spades },
      { rank: Rank.Three, suit: Suit.Spades },
      { rank: Rank.Four, suit: Suit.Spades },
      { rank: Rank.Five, suit: Suit.Spades },
      { rank: Rank.Six, suit: Suit.Spades },
    ];
    const result = HandEvaluator.evaluateHand(hand);
    expect(result.handType).toBe(HandType.StraightFlush);
  });

  it('should correctly identify four of a kind', () => {
    const hand = [
      { rank: Rank.Ace, suit: Suit.Spades },
      { rank: Rank.Ace, suit: Suit.Hearts },
      { rank: Rank.Ace, suit: Suit.Diamonds },
      { rank: Rank.Ace, suit: Suit.Clubs },
      { rank: Rank.Two, suit: Suit.Spades },
    ];
    const result = HandEvaluator.evaluateHand(hand);
    expect(result.handType).toBe(HandType.FourOfAKind);
  });
});

describe('Game Engine', () => {
  it('should create a deck with 52 cards', () => {
    const game = new GameEngine(2);
    // Accessing private member for test purposes. In a real scenario, consider a getter.
    // @ts-ignore
    expect(game.deck.length).toBe(52);
  });

  it('should deal 13 cards to each player', () => {
    const game = new GameEngine(2);
    game.dealCards();
    const players = game.getPlayers();
    expect(players[0].hand.length).toBe(13);
    expect(players[1].hand.length).toBe(13);
  });
});
