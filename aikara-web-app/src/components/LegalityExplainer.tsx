/**
 * LegalityExplainer Component
 *
 * Displays Chinese Poker bridge arrangement legality with visual explanation.
 * Follows H55 hypothesis - Show bridge rule proof for educational UI.
 *
 * @module LegalityExplainer
 * @version 1.0.0
 * @author AiCan Dev Scientific Method Framework
 */

'use client';

import React, { useState, useMemo, useCallback } from 'react';
import { Box, Card, CardContent, Typography, Tooltip, Chip, Stack, Paper } from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import InfoIcon from '@mui/icons-material/Info';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

/**
 * Card suit enumeration
 */
export type Suit = 'hearts' | 'diamonds' | 'clubs' | 'spades';

/**
 * Card rank enumeration (2-14 where 11=J, 12=Q, 13=K, 14=A)
 */
export type Rank = 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14;

/**
 * Playing card interface
 */
export interface PlayingCard {
  suit: Suit;
  rank: Rank;
}

/**
 * Hand class types for Chinese Poker
 */
export type HandClass =
  | 'High Card'
  | 'Pair'
  | 'Two Pair'
  | 'Three of a Kind'
  | 'Straight'
  | 'Flush'
  | 'Full House'
  | 'Four of a Kind'
  | 'Straight Flush'
  | 'Royal Flush';

/**
 * Hand evaluation result
 */
export interface HandEvaluation {
  handClass: HandClass;
  strength: number; // Higher is better (0-9)
  description: string;
  cards: PlayingCard[];
}

/**
 * Legality check result
 */
export interface LegalityCheck {
  isLegal: boolean;
  frontValid: boolean;
  middleValid: boolean;
  frontToMiddle: boolean;
  middleToBack: boolean;
  violations: string[];
}

/**
 * Component props
 */
export interface LegalityExplainerProps {
  front: PlayingCard[];
  middle: PlayingCard[];
  back: PlayingCard[];
  className?: string;
}

// ============================================================================
// HAND EVALUATION LOGIC
// ============================================================================

/**
 * Get display name for card rank
 */
const getRankName = (rank: Rank): string => {
  const rankMap: Record<Rank, string> = {
    2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9', 10: '10',
    11: 'J', 12: 'Q', 13: 'K', 14: 'A'
  };
  return rankMap[rank];
};

/**
 * Get suit symbol
 */
const getSuitSymbol = (suit: Suit): string => {
  const suitMap: Record<Suit, string> = {
    hearts: '♥',
    diamonds: '♦',
    clubs: '♣',
    spades: '♠'
  };
  return suitMap[suit];
};

/**
 * Get suit color
 */
const getSuitColor = (suit: Suit): string => {
  return suit === 'hearts' || suit === 'diamonds' ? '#ef4444' : '#1f2937';
};

/**
 * Evaluate hand and determine its class
 * @param cards Array of playing cards (3 or 5 cards)
 * @returns HandEvaluation result
 */
const evaluateHand = (cards: PlayingCard[]): HandEvaluation => {
  const sortedCards = [...cards].sort((a, b) => b.rank - a.rank);
  const rankCounts = new Map<Rank, number>();
  const suitCounts = new Map<Suit, number>();

  // Count ranks and suits
  sortedCards.forEach(card => {
    rankCounts.set(card.rank, (rankCounts.get(card.rank) || 0) + 1);
    suitCounts.set(card.suit, (suitCounts.get(card.suit) || 0) + 1);
  });

  const counts = Array.from(rankCounts.values()).sort((a, b) => b - a);
  const isFlush = suitCounts.size === 1 && sortedCards.length === 5;
  const isStraight = checkStraight(sortedCards);

  // Only evaluate straights and flushes for 5-card hands
  if (sortedCards.length === 5) {
    // Royal Flush
    if (isFlush && isStraight && sortedCards[0].rank === 14) {
      return {
        handClass: 'Royal Flush',
        strength: 9,
        description: 'A, K, Q, J, 10 of the same suit',
        cards: sortedCards
      };
    }

    // Straight Flush
    if (isFlush && isStraight) {
      return {
        handClass: 'Straight Flush',
        strength: 8,
        description: 'Five sequential cards of the same suit',
        cards: sortedCards
      };
    }

    // Four of a Kind
    if (counts[0] === 4) {
      const quad = Array.from(rankCounts.entries()).find(([, count]) => count === 4)?.[0];
      return {
        handClass: 'Four of a Kind',
        strength: 7,
        description: `Four ${getRankName(quad!)}s`,
        cards: sortedCards
      };
    }

    // Full House
    if (counts[0] === 3 && counts[1] === 2) {
      const triple = Array.from(rankCounts.entries()).find(([, count]) => count === 3)?.[0];
      const pair = Array.from(rankCounts.entries()).find(([, count]) => count === 2)?.[0];
      return {
        handClass: 'Full House',
        strength: 6,
        description: `${getRankName(triple!)}s full of ${getRankName(pair!)}s`,
        cards: sortedCards
      };
    }

    // Flush
    if (isFlush) {
      return {
        handClass: 'Flush',
        strength: 5,
        description: `Five ${sortedCards[0].suit}`,
        cards: sortedCards
      };
    }

    // Straight
    if (isStraight) {
      return {
        handClass: 'Straight',
        strength: 4,
        description: `Five sequential cards`,
        cards: sortedCards
      };
    }
  }

  // Three of a Kind (both 3 and 5 card hands)
  if (counts[0] === 3) {
    const triple = Array.from(rankCounts.entries()).find(([, count]) => count === 3)?.[0];
    return {
      handClass: 'Three of a Kind',
      strength: 3,
      description: `Three ${getRankName(triple!)}s`,
      cards: sortedCards
    };
  }

  // Two Pair (5 card hands only)
  if (sortedCards.length === 5 && counts[0] === 2 && counts[1] === 2) {
    const pairs = Array.from(rankCounts.entries())
      .filter(([, count]) => count === 2)
      .map(([rank]) => rank)
      .sort((a, b) => b - a);
    return {
      handClass: 'Two Pair',
      strength: 2,
      description: `${getRankName(pairs[0])}s and ${getRankName(pairs[1])}s`,
      cards: sortedCards
    };
  }

  // Pair (both 3 and 5 card hands)
  if (counts[0] === 2) {
    const pair = Array.from(rankCounts.entries()).find(([, count]) => count === 2)?.[0];
    return {
      handClass: 'Pair',
      strength: 1,
      description: `Pair of ${getRankName(pair!)}s`,
      cards: sortedCards
    };
  }

  // High Card
  return {
    handClass: 'High Card',
    strength: 0,
    description: `${getRankName(sortedCards[0].rank)} high`,
    cards: sortedCards
  };
};

/**
 * Check if cards form a straight
 */
const checkStraight = (sortedCards: PlayingCard[]): boolean => {
  if (sortedCards.length !== 5) return false;

  // Check regular straight
  let isStraight = true;
  for (let i = 0; i < sortedCards.length - 1; i++) {
    if (sortedCards[i].rank - sortedCards[i + 1].rank !== 1) {
      isStraight = false;
      break;
    }
  }

  // Check wheel (A-2-3-4-5)
  if (!isStraight && sortedCards[0].rank === 14) {
    const wheelRanks = [14, 5, 4, 3, 2];
    isStraight = sortedCards.every((card, i) => card.rank === wheelRanks[i]);
  }

  return isStraight;
};

/**
 * Check legality of arrangement
 */
const checkLegality = (
  frontEval: HandEvaluation,
  middleEval: HandEvaluation,
  backEval: HandEvaluation
): LegalityCheck => {
  const violations: string[] = [];

  // Front hand can only be 3 cards (no straight/flush possible)
  const frontValid = frontEval.cards.length === 3;
  if (!frontValid) {
    violations.push('Front hand must contain exactly 3 cards');
  }

  // Middle hand must be 5 cards
  const middleValid = middleEval.cards.length === 5;
  if (!middleValid) {
    violations.push('Middle hand must contain exactly 5 cards');
  }

  // Back hand must be 5 cards
  const backValid = backEval.cards.length === 5;
  if (!backValid) {
    violations.push('Back hand must contain exactly 5 cards');
  }

  // Compare front to middle (front must be weaker or equal)
  const frontToMiddle = frontEval.strength <= middleEval.strength;
  if (!frontToMiddle) {
    violations.push(`Front hand (${frontEval.handClass}) is stronger than Middle hand (${middleEval.handClass})`);
  }

  // Compare middle to back (middle must be weaker or equal)
  const middleToBack = middleEval.strength <= backEval.strength;
  if (!middleToBack) {
    violations.push(`Middle hand (${middleEval.handClass}) is stronger than Back hand (${backEval.handClass})`);
  }

  const isLegal = frontValid && middleValid && backValid && frontToMiddle && middleToBack;

  return {
    isLegal,
    frontValid,
    middleValid,
    frontToMiddle,
    middleToBack,
    violations
  };
};

// ============================================================================
// COMPONENT
// ============================================================================

/**
 * LegalityExplainer component displaying Chinese Poker arrangement legality
 */
export const LegalityExplainer: React.FC<LegalityExplainerProps> = React.memo(({
  front,
  middle,
  back,
  className = ''
}) => {
  const [hoveredHand, setHoveredHand] = useState<'front' | 'middle' | 'back' | null>(null);

  // Evaluate hands
  const frontEval = useMemo(() => evaluateHand(front), [front]);
  const middleEval = useMemo(() => evaluateHand(middle), [middle]);
  const backEval = useMemo(() => evaluateHand(back), [back]);

  // Check legality
  const legalityCheck = useMemo(
    () => checkLegality(frontEval, middleEval, backEval),
    [frontEval, middleEval, backEval]
  );

  const handleHandHover = useCallback((hand: 'front' | 'middle' | 'back' | null) => {
    setHoveredHand(hand);
  }, []);

  return (
    <Box className={className} sx={{ width: '100%', maxWidth: 1200, mx: 'auto', p: 2 }}>
      {/* Overall Status */}
      <Paper
        elevation={2}
        sx={{
          p: 2,
          mb: 3,
          bgcolor: legalityCheck.isLegal ? '#f0fdf4' : '#fef2f2',
          borderLeft: 4,
          borderColor: legalityCheck.isLegal ? '#22c55e' : '#ef4444'
        }}
      >
        <Stack direction="row" alignItems="center" spacing={2}>
          {legalityCheck.isLegal ? (
            <CheckCircleIcon sx={{ fontSize: 32, color: '#22c55e' }} />
          ) : (
            <CancelIcon sx={{ fontSize: 32, color: '#ef4444' }} />
          )}
          <Box>
            <Typography variant="h6" fontWeight="bold">
              {legalityCheck.isLegal ? 'Legal Arrangement ✓' : 'Illegal Arrangement ✗'}
            </Typography>
            {legalityCheck.violations.length > 0 && (
              <Typography variant="body2" color="error" sx={{ mt: 1 }}>
                {legalityCheck.violations.join(' • ')}
              </Typography>
            )}
          </Box>
        </Stack>
      </Paper>

      {/* Hands Display */}
      <Stack spacing={3}>
        {/* Front Hand */}
        <HandDisplay
          title="Front Hand (3 cards)"
          evaluation={frontEval}
          position="front"
          isHovered={hoveredHand === 'front'}
          onHover={handleHandHover}
        />

        {/* Front to Middle Comparison */}
        <ComparisonArrow
          isValid={legalityCheck.frontToMiddle}
          fromHand="Front"
          toHand="Middle"
          fromClass={frontEval.handClass}
          toClass={middleEval.handClass}
        />

        {/* Middle Hand */}
        <HandDisplay
          title="Middle Hand (5 cards)"
          evaluation={middleEval}
          position="middle"
          isHovered={hoveredHand === 'middle'}
          onHover={handleHandHover}
        />

        {/* Middle to Back Comparison */}
        <ComparisonArrow
          isValid={legalityCheck.middleToBack}
          fromHand="Middle"
          toHand="Back"
          fromClass={middleEval.handClass}
          toClass={backEval.handClass}
        />

        {/* Back Hand */}
        <HandDisplay
          title="Back Hand (5 cards)"
          evaluation={backEval}
          position="back"
          isHovered={hoveredHand === 'back'}
          onHover={handleHandHover}
        />
      </Stack>

      {/* Legend */}
      <Paper elevation={1} sx={{ mt: 4, p: 2, bgcolor: '#f9fafb' }}>
        <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1 }}>
          <InfoIcon sx={{ fontSize: 20, color: '#6b7280' }} />
          <Typography variant="subtitle2" fontWeight="bold">
            Chinese Poker Rules
          </Typography>
        </Stack>
        <Typography variant="body2" color="text.secondary">
          • Front hand must be weaker than or equal to Middle hand
          <br />
          • Middle hand must be weaker than or equal to Back hand
          <br />
          • Front hand (3 cards) cannot form straights or flushes
          <br />
          • Violating these rules results in a "fouled hand" and automatic loss
        </Typography>
      </Paper>
    </Box>
  );
});

LegalityExplainer.displayName = 'LegalityExplainer';

// ============================================================================
// SUB-COMPONENTS
// ============================================================================

/**
 * Hand display component
 */
interface HandDisplayProps {
  title: string;
  evaluation: HandEvaluation;
  position: 'front' | 'middle' | 'back';
  isHovered: boolean;
  onHover: (hand: 'front' | 'middle' | 'back' | null) => void;
}

const HandDisplay: React.FC<HandDisplayProps> = React.memo(({
  title,
  evaluation,
  position,
  isHovered,
  onHover
}) => {
  return (
    <Card
      elevation={isHovered ? 6 : 2}
      onMouseEnter={() => onHover(position)}
      onMouseLeave={() => onHover(null)}
      sx={{
        transition: 'all 0.3s ease',
        transform: isHovered ? 'scale(1.02)' : 'scale(1)',
        cursor: 'pointer'
      }}
    >
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
          <Typography variant="h6" fontWeight="bold">
            {title}
          </Typography>
          <Tooltip
            title={`${evaluation.handClass}: ${evaluation.description}`}
            arrow
            placement="top"
          >
            <Chip
              label={evaluation.handClass}
              color={getHandClassColor(evaluation.strength)}
              size="medium"
              sx={{ fontWeight: 'bold' }}
            />
          </Tooltip>
        </Stack>

        {/* Cards Display */}
        <Stack direction="row" spacing={1} flexWrap="wrap">
          {evaluation.cards.map((card, index) => (
            <PlayingCardDisplay key={`${card.suit}-${card.rank}-${index}`} card={card} />
          ))}
        </Stack>

        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          {evaluation.description}
        </Typography>
      </CardContent>
    </Card>
  );
});

HandDisplay.displayName = 'HandDisplay';

/**
 * Playing card display component
 */
interface PlayingCardDisplayProps {
  card: PlayingCard;
}

const PlayingCardDisplay: React.FC<PlayingCardDisplayProps> = React.memo(({ card }) => {
  const color = getSuitColor(card.suit);

  return (
    <Paper
      elevation={3}
      sx={{
        width: 60,
        height: 84,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        bgcolor: 'white',
        border: 1,
        borderColor: '#e5e7eb',
        borderRadius: 1
      }}
    >
      <Typography variant="h5" fontWeight="bold" sx={{ color }}>
        {getRankName(card.rank)}
      </Typography>
      <Typography variant="h4" sx={{ color, lineHeight: 1 }}>
        {getSuitSymbol(card.suit)}
      </Typography>
    </Paper>
  );
});

PlayingCardDisplay.displayName = 'PlayingCardDisplay';

/**
 * Comparison arrow component
 */
interface ComparisonArrowProps {
  isValid: boolean;
  fromHand: string;
  toHand: string;
  fromClass: HandClass;
  toClass: HandClass;
}

const ComparisonArrow: React.FC<ComparisonArrowProps> = React.memo(({
  isValid,
  fromHand,
  toHand,
  fromClass,
  toClass
}) => {
  return (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        py: 1
      }}
    >
      <Stack direction="row" alignItems="center" spacing={2}>
        <Typography variant="body2" fontWeight="medium">
          {fromHand} ({fromClass})
        </Typography>
        <Typography variant="h6" fontWeight="bold" sx={{ color: isValid ? '#22c55e' : '#ef4444' }}>
          ≤
        </Typography>
        <Typography variant="body2" fontWeight="medium">
          {toHand} ({toClass})
        </Typography>
        {isValid ? (
          <CheckCircleIcon sx={{ fontSize: 24, color: '#22c55e' }} />
        ) : (
          <CancelIcon sx={{ fontSize: 24, color: '#ef4444' }} />
        )}
      </Stack>
    </Box>
  );
});

ComparisonArrow.displayName = 'ComparisonArrow';

/**
 * Get color for hand class chip
 */
const getHandClassColor = (strength: number): 'default' | 'primary' | 'secondary' | 'error' | 'warning' | 'info' | 'success' => {
  if (strength >= 7) return 'error'; // Very strong
  if (strength >= 5) return 'warning'; // Strong
  if (strength >= 3) return 'info'; // Medium
  if (strength >= 1) return 'primary'; // Weak
  return 'default'; // High card
};

export default LegalityExplainer;
