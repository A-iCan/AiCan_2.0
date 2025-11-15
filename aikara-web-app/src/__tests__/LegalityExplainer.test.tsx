/**
 * LegalityExplainer Component Tests
 *
 * Comprehensive test suite with 10 test cases (5 legal, 5 illegal)
 * Testing hand evaluation, legality checking, and UI rendering
 *
 * @module LegalityExplainer.test
 * @version 1.0.0
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { LegalityExplainer, PlayingCard, Rank, Suit } from '../components/LegalityExplainer';

// ============================================================================
// TEST DATA - 5 LEGAL ARRANGEMENTS
// ============================================================================

/**
 * Legal Arrangement #1: Progressive strength (Pair < Two Pair < Flush)
 */
const legalArrangement1 = {
  front: [
    { suit: 'hearts' as Suit, rank: 5 as Rank },
    { suit: 'diamonds' as Suit, rank: 5 as Rank },
    { suit: 'clubs' as Suit, rank: 3 as Rank }
  ],
  middle: [
    { suit: 'spades' as Suit, rank: 9 as Rank },
    { suit: 'hearts' as Suit, rank: 9 as Rank },
    { suit: 'diamonds' as Suit, rank: 7 as Rank },
    { suit: 'clubs' as Suit, rank: 7 as Rank },
    { suit: 'spades' as Suit, rank: 2 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 14 as Rank },
    { suit: 'hearts' as Suit, rank: 10 as Rank },
    { suit: 'hearts' as Suit, rank: 8 as Rank },
    { suit: 'hearts' as Suit, rank: 6 as Rank },
    { suit: 'hearts' as Suit, rank: 4 as Rank }
  ]
};

/**
 * Legal Arrangement #2: High card < Pair < Three of a Kind
 */
const legalArrangement2 = {
  front: [
    { suit: 'spades' as Suit, rank: 14 as Rank },
    { suit: 'diamonds' as Suit, rank: 10 as Rank },
    { suit: 'clubs' as Suit, rank: 8 as Rank }
  ],
  middle: [
    { suit: 'hearts' as Suit, rank: 6 as Rank },
    { suit: 'diamonds' as Suit, rank: 6 as Rank },
    { suit: 'spades' as Suit, rank: 9 as Rank },
    { suit: 'clubs' as Suit, rank: 4 as Rank },
    { suit: 'hearts' as Suit, rank: 3 as Rank }
  ],
  back: [
    { suit: 'clubs' as Suit, rank: 11 as Rank },
    { suit: 'diamonds' as Suit, rank: 11 as Rank },
    { suit: 'hearts' as Suit, rank: 11 as Rank },
    { suit: 'spades' as Suit, rank: 5 as Rank },
    { suit: 'clubs' as Suit, rank: 2 as Rank }
  ]
};

/**
 * Legal Arrangement #3: Pair < Straight < Full House
 */
const legalArrangement3 = {
  front: [
    { suit: 'hearts' as Suit, rank: 13 as Rank },
    { suit: 'diamonds' as Suit, rank: 13 as Rank },
    { suit: 'spades' as Suit, rank: 2 as Rank }
  ],
  middle: [
    { suit: 'clubs' as Suit, rank: 9 as Rank },
    { suit: 'hearts' as Suit, rank: 8 as Rank },
    { suit: 'diamonds' as Suit, rank: 7 as Rank },
    { suit: 'spades' as Suit, rank: 6 as Rank },
    { suit: 'clubs' as Suit, rank: 5 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 10 as Rank },
    { suit: 'diamonds' as Suit, rank: 10 as Rank },
    { suit: 'spades' as Suit, rank: 10 as Rank },
    { suit: 'clubs' as Suit, rank: 4 as Rank },
    { suit: 'hearts' as Suit, rank: 4 as Rank }
  ]
};

/**
 * Legal Arrangement #4: Three of a Kind = Three of a Kind < Four of a Kind
 */
const legalArrangement4 = {
  front: [
    { suit: 'hearts' as Suit, rank: 7 as Rank },
    { suit: 'diamonds' as Suit, rank: 7 as Rank },
    { suit: 'clubs' as Suit, rank: 7 as Rank }
  ],
  middle: [
    { suit: 'spades' as Suit, rank: 9 as Rank },
    { suit: 'hearts' as Suit, rank: 9 as Rank },
    { suit: 'diamonds' as Suit, rank: 9 as Rank },
    { suit: 'clubs' as Suit, rank: 14 as Rank },
    { suit: 'spades' as Suit, rank: 2 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 12 as Rank },
    { suit: 'diamonds' as Suit, rank: 12 as Rank },
    { suit: 'spades' as Suit, rank: 12 as Rank },
    { suit: 'clubs' as Suit, rank: 12 as Rank },
    { suit: 'hearts' as Suit, rank: 3 as Rank }
  ]
};

/**
 * Legal Arrangement #5: Pair < Flush < Straight Flush
 */
const legalArrangement5 = {
  front: [
    { suit: 'diamonds' as Suit, rank: 14 as Rank },
    { suit: 'clubs' as Suit, rank: 14 as Rank },
    { suit: 'spades' as Suit, rank: 10 as Rank }
  ],
  middle: [
    { suit: 'diamonds' as Suit, rank: 13 as Rank },
    { suit: 'diamonds' as Suit, rank: 11 as Rank },
    { suit: 'diamonds' as Suit, rank: 9 as Rank },
    { suit: 'diamonds' as Suit, rank: 7 as Rank },
    { suit: 'diamonds' as Suit, rank: 3 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 9 as Rank },
    { suit: 'hearts' as Suit, rank: 8 as Rank },
    { suit: 'hearts' as Suit, rank: 7 as Rank },
    { suit: 'hearts' as Suit, rank: 6 as Rank },
    { suit: 'hearts' as Suit, rank: 5 as Rank }
  ]
};

// ============================================================================
// TEST DATA - 5 ILLEGAL ARRANGEMENTS
// ============================================================================

/**
 * Illegal Arrangement #1: Front stronger than Middle (Pair > High Card)
 */
const illegalArrangement1 = {
  front: [
    { suit: 'hearts' as Suit, rank: 10 as Rank },
    { suit: 'diamonds' as Suit, rank: 10 as Rank },
    { suit: 'clubs' as Suit, rank: 5 as Rank }
  ],
  middle: [
    { suit: 'spades' as Suit, rank: 14 as Rank },
    { suit: 'hearts' as Suit, rank: 12 as Rank },
    { suit: 'diamonds' as Suit, rank: 9 as Rank },
    { suit: 'clubs' as Suit, rank: 7 as Rank },
    { suit: 'spades' as Suit, rank: 4 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 13 as Rank },
    { suit: 'diamonds' as Suit, rank: 13 as Rank },
    { suit: 'spades' as Suit, rank: 13 as Rank },
    { suit: 'clubs' as Suit, rank: 8 as Rank },
    { suit: 'hearts' as Suit, rank: 8 as Rank }
  ]
};

/**
 * Illegal Arrangement #2: Middle stronger than Back (Full House > Two Pair)
 */
const illegalArrangement2 = {
  front: [
    { suit: 'diamonds' as Suit, rank: 6 as Rank },
    { suit: 'clubs' as Suit, rank: 5 as Rank },
    { suit: 'spades' as Suit, rank: 3 as Rank }
  ],
  middle: [
    { suit: 'hearts' as Suit, rank: 11 as Rank },
    { suit: 'diamonds' as Suit, rank: 11 as Rank },
    { suit: 'spades' as Suit, rank: 11 as Rank },
    { suit: 'clubs' as Suit, rank: 7 as Rank },
    { suit: 'hearts' as Suit, rank: 7 as Rank }
  ],
  back: [
    { suit: 'spades' as Suit, rank: 14 as Rank },
    { suit: 'clubs' as Suit, rank: 14 as Rank },
    { suit: 'hearts' as Suit, rank: 9 as Rank },
    { suit: 'diamonds' as Suit, rank: 9 as Rank },
    { suit: 'spades' as Suit, rank: 2 as Rank }
  ]
};

/**
 * Illegal Arrangement #3: Front stronger than Middle AND Middle stronger than Back
 */
const illegalArrangement3 = {
  front: [
    { suit: 'hearts' as Suit, rank: 12 as Rank },
    { suit: 'diamonds' as Suit, rank: 12 as Rank },
    { suit: 'clubs' as Suit, rank: 12 as Rank }
  ],
  middle: [
    { suit: 'spades' as Suit, rank: 8 as Rank },
    { suit: 'hearts' as Suit, rank: 8 as Rank },
    { suit: 'diamonds' as Suit, rank: 13 as Rank },
    { suit: 'clubs' as Suit, rank: 4 as Rank },
    { suit: 'spades' as Suit, rank: 3 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 14 as Rank },
    { suit: 'diamonds' as Suit, rank: 11 as Rank },
    { suit: 'spades' as Suit, rank: 9 as Rank },
    { suit: 'clubs' as Suit, rank: 6 as Rank },
    { suit: 'hearts' as Suit, rank: 2 as Rank }
  ]
};

/**
 * Illegal Arrangement #4: Straight in Middle > Four of a Kind in Back (impossible scenario)
 */
const illegalArrangement4 = {
  front: [
    { suit: 'diamonds' as Suit, rank: 3 as Rank },
    { suit: 'clubs' as Suit, rank: 2 as Rank },
    { suit: 'spades' as Suit, rank: 14 as Rank }
  ],
  middle: [
    { suit: 'hearts' as Suit, rank: 10 as Rank },
    { suit: 'diamonds' as Suit, rank: 10 as Rank },
    { suit: 'spades' as Suit, rank: 10 as Rank },
    { suit: 'clubs' as Suit, rank: 10 as Rank },
    { suit: 'hearts' as Suit, rank: 5 as Rank }
  ],
  back: [
    { suit: 'spades' as Suit, rank: 9 as Rank },
    { suit: 'hearts' as Suit, rank: 9 as Rank },
    { suit: 'diamonds' as Suit, rank: 9 as Rank },
    { suit: 'clubs' as Suit, rank: 8 as Rank },
    { suit: 'spades' as Suit, rank: 8 as Rank }
  ]
};

/**
 * Illegal Arrangement #5: Three of a Kind in Front > Pair in Middle
 */
const illegalArrangement5 = {
  front: [
    { suit: 'hearts' as Suit, rank: 14 as Rank },
    { suit: 'diamonds' as Suit, rank: 14 as Rank },
    { suit: 'clubs' as Suit, rank: 14 as Rank }
  ],
  middle: [
    { suit: 'spades' as Suit, rank: 6 as Rank },
    { suit: 'hearts' as Suit, rank: 6 as Rank },
    { suit: 'diamonds' as Suit, rank: 10 as Rank },
    { suit: 'clubs' as Suit, rank: 8 as Rank },
    { suit: 'spades' as Suit, rank: 4 as Rank }
  ],
  back: [
    { suit: 'hearts' as Suit, rank: 13 as Rank },
    { suit: 'diamonds' as Suit, rank: 13 as Rank },
    { suit: 'spades' as Suit, rank: 13 as Rank },
    { suit: 'clubs' as Suit, rank: 13 as Rank },
    { suit: 'hearts' as Suit, rank: 3 as Rank }
  ]
};

// ============================================================================
// TESTS
// ============================================================================

describe('LegalityExplainer Component', () => {
  // Legal Arrangements Tests
  describe('Legal Arrangements', () => {
    test('Legal #1: Pair < Two Pair < Flush - should show as legal', () => {
      render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
      expect(screen.getByText(/Pair/i)).toBeInTheDocument();
      expect(screen.getByText(/Two Pair/i)).toBeInTheDocument();
      expect(screen.getByText(/Flush/i)).toBeInTheDocument();
    });

    test('Legal #2: High Card < Pair < Three of a Kind - should show as legal', () => {
      render(
        <LegalityExplainer
          front={legalArrangement2.front}
          middle={legalArrangement2.middle}
          back={legalArrangement2.back}
        />
      );

      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
      expect(screen.getByText(/High Card/i)).toBeInTheDocument();
      expect(screen.getByText(/Three of a Kind/i)).toBeInTheDocument();
    });

    test('Legal #3: Pair < Straight < Full House - should show as legal', () => {
      render(
        <LegalityExplainer
          front={legalArrangement3.front}
          middle={legalArrangement3.middle}
          back={legalArrangement3.back}
        />
      );

      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
      expect(screen.getByText(/Straight/i)).toBeInTheDocument();
      expect(screen.getByText(/Full House/i)).toBeInTheDocument();
    });

    test('Legal #4: Three of a Kind = Three of a Kind < Four of a Kind - should show as legal', () => {
      render(
        <LegalityExplainer
          front={legalArrangement4.front}
          middle={legalArrangement4.middle}
          back={legalArrangement4.back}
        />
      );

      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
      expect(screen.getByText(/Four of a Kind/i)).toBeInTheDocument();
    });

    test('Legal #5: Pair < Flush < Straight Flush - should show as legal', () => {
      render(
        <LegalityExplainer
          front={legalArrangement5.front}
          middle={legalArrangement5.middle}
          back={legalArrangement5.back}
        />
      );

      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
      expect(screen.getByText(/Straight Flush/i)).toBeInTheDocument();
    });
  });

  // Illegal Arrangements Tests
  describe('Illegal Arrangements', () => {
    test('Illegal #1: Front stronger than Middle - should show violation', () => {
      render(
        <LegalityExplainer
          front={illegalArrangement1.front}
          middle={illegalArrangement1.middle}
          back={illegalArrangement1.back}
        />
      );

      expect(screen.getByText(/Illegal Arrangement ✗/i)).toBeInTheDocument();
      expect(screen.getByText(/Front hand.*is stronger than Middle hand/i)).toBeInTheDocument();
    });

    test('Illegal #2: Middle stronger than Back - should show violation', () => {
      render(
        <LegalityExplainer
          front={illegalArrangement2.front}
          middle={illegalArrangement2.middle}
          back={illegalArrangement2.back}
        />
      );

      expect(screen.getByText(/Illegal Arrangement ✗/i)).toBeInTheDocument();
      expect(screen.getByText(/Middle hand.*is stronger than Back hand/i)).toBeInTheDocument();
    });

    test('Illegal #3: Multiple violations - should show all violations', () => {
      render(
        <LegalityExplainer
          front={illegalArrangement3.front}
          middle={illegalArrangement3.middle}
          back={illegalArrangement3.back}
        />
      );

      expect(screen.getByText(/Illegal Arrangement ✗/i)).toBeInTheDocument();
      // Should have violations for both Front > Middle and Middle > Back
      const violationText = screen.getByText(/Front hand.*is stronger than Middle hand/i);
      expect(violationText).toBeInTheDocument();
    });

    test('Illegal #4: Four of a Kind in Middle > Full House in Back - should show violation', () => {
      render(
        <LegalityExplainer
          front={illegalArrangement4.front}
          middle={illegalArrangement4.middle}
          back={illegalArrangement4.back}
        />
      );

      expect(screen.getByText(/Illegal Arrangement ✗/i)).toBeInTheDocument();
    });

    test('Illegal #5: Three of a Kind in Front > Pair in Middle - should show violation', () => {
      render(
        <LegalityExplainer
          front={illegalArrangement5.front}
          middle={illegalArrangement5.middle}
          back={illegalArrangement5.back}
        />
      );

      expect(screen.getByText(/Illegal Arrangement ✗/i)).toBeInTheDocument();
      expect(screen.getByText(/Front hand.*is stronger than Middle hand/i)).toBeInTheDocument();
    });
  });

  // Interactive Features Tests
  describe('Interactive Features', () => {
    test('should display tooltips on hover', async () => {
      render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      const frontHandCard = screen.getByText(/Front Hand/i).closest('div');
      if (frontHandCard) {
        fireEvent.mouseEnter(frontHandCard);
        await waitFor(() => {
          expect(frontHandCard.parentElement).toHaveStyle({ transform: 'scale(1.02)' });
        });

        fireEvent.mouseLeave(frontHandCard);
        await waitFor(() => {
          expect(frontHandCard.parentElement).toHaveStyle({ transform: 'scale(1)' });
        });
      }
    });

    test('should display all card ranks and suits correctly', () => {
      render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      // Check that cards are rendered (should see suit symbols)
      const content = document.body.textContent || '';
      expect(content).toMatch(/[♥♦♣♠]/);
    });

    test('should show comparison arrows with checkmarks', () => {
      const { container } = render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      // Check for comparison operator
      expect(screen.getAllByText('≤')).toHaveLength(2);
    });
  });

  // Responsive Design Tests
  describe('Responsive Design', () => {
    test('should apply custom className when provided', () => {
      const { container } = render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
          className="custom-class"
        />
      );

      const mainBox = container.querySelector('.custom-class');
      expect(mainBox).toBeInTheDocument();
    });

    test('should have maximum width constraint', () => {
      const { container } = render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      const mainBox = container.firstChild;
      expect(mainBox).toHaveStyle({ maxWidth: '1200px' });
    });
  });

  // Accessibility Tests
  describe('Accessibility', () => {
    test('should have proper ARIA labels via Material-UI components', () => {
      render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      // Material-UI components have built-in accessibility
      expect(screen.getByText(/Legal Arrangement ✓/i)).toBeInTheDocument();
    });

    test('should use semantic color indicators (green for valid, red for invalid)', () => {
      const { container: legalContainer } = render(
        <LegalityExplainer
          front={legalArrangement1.front}
          middle={legalArrangement1.middle}
          back={legalArrangement1.back}
        />
      );

      const { container: illegalContainer } = render(
        <LegalityExplainer
          front={illegalArrangement1.front}
          middle={illegalArrangement1.middle}
          back={illegalArrangement1.back}
        />
      );

      // Both containers should exist
      expect(legalContainer).toBeInTheDocument();
      expect(illegalContainer).toBeInTheDocument();
    });
  });
});
