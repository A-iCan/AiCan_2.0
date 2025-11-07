/**
 * Chinese Poker (Binh Xập Xám) Rules and Hand Validation
 *
 * This module implements the complete rule set for Chinese Poker including:
 * - Hand ranking and evaluation
 * - Arrangement validation (Front <= Middle <= Bottom)
 * - Scoring system with bonuses and penalties
 * - Win/loss determination
 */
/**
 * Chinese Poker hand types (traditional poker rankings with modifications)
 */
export var HandRanking;
(function (HandRanking) {
    HandRanking[HandRanking["HighCard"] = 0] = "HighCard";
    HandRanking[HandRanking["Pair"] = 100] = "Pair";
    HandRanking[HandRanking["TwoPair"] = 200] = "TwoPair";
    HandRanking[HandRanking["ThreeOfAKind"] = 300] = "ThreeOfAKind";
    HandRanking[HandRanking["Straight"] = 400] = "Straight";
    HandRanking[HandRanking["Flush"] = 500] = "Flush";
    HandRanking[HandRanking["FullHouse"] = 600] = "FullHouse";
    HandRanking[HandRanking["FourOfAKind"] = 700] = "FourOfAKind";
    HandRanking[HandRanking["StraightFlush"] = 800] = "StraightFlush";
    HandRanking[HandRanking["RoyalFlush"] = 900] = "RoyalFlush";
})(HandRanking || (HandRanking = {}));
/**
 * Convert card rank to numeric value for comparison
 */
function rankValue(rank) {
    const values = {
        'A': 14,
        'K': 13,
        'Q': 12,
        'J': 11,
        'T': 10,
        '9': 9,
        '8': 8,
        '7': 7,
        '6': 6,
        '5': 5,
        '4': 4,
        '3': 3,
        '2': 2,
    };
    return values[rank] || 0;
}
/**
 * Check if cards form a valid flush (all same suit)
 */
function isFlush(cards) {
    if (cards.length < 5)
        return false;
    const suit = cards[0].suit;
    return cards.every(c => c.suit === suit);
}
/**
 * Check if cards form a valid straight (consecutive ranks)
 */
function isStraight(cards) {
    if (cards.length < 5)
        return false;
    const sorted = [...cards]
        .map(c => rankValue(c.rank))
        .sort((a, b) => a - b);
    // Check for regular straight
    let isStraightSequence = true;
    for (let i = 1; i < sorted.length; i++) {
        if (sorted[i] !== sorted[i - 1] + 1) {
            isStraightSequence = false;
            break;
        }
    }
    // Check for A-2-3-4-5 (wheel) - ace counts as 1
    if (!isStraightSequence && sorted[0] === 2 && sorted[sorted.length - 1] === 14) {
        isStraightSequence = sorted.slice(1).every((v, i, arr) => i === 0 || v === arr[i - 1] + 1);
    }
    return isStraightSequence;
}
/**
 * Evaluate a single hand (up to 5 cards for middle/bottom, 3 cards for front)
 *
 * For front hand (3 cards):
 * - High card
 * - Pair
 * - Three of a kind (best possible hand with 3 cards)
 *
 * For middle/bottom hands (5 cards):
 * - All standard poker rankings apply
 */
export function evaluateHand(cards) {
    const isValid = cards.length > 0 && cards.length <= 5;
    if (!isValid) {
        return {
            ranking: HandRanking.HighCard,
            rankName: 'Invalid hand',
            cards,
            score: -1,
            isValid: false,
        };
    }
    // Count occurrences of each rank
    const rankCounts = new Map();
    cards.forEach(card => {
        rankCounts.set(card.rank, (rankCounts.get(card.rank) || 0) + 1);
    });
    const counts = Array.from(rankCounts.values()).sort((a, b) => b - a);
    const cardsSorted = [...cards].sort((a, b) => rankValue(b.rank) - rankValue(a.rank));
    // Determine hand ranking
    let ranking = HandRanking.HighCard;
    let rankName = 'High Card';
    let score = cardsSorted.map(c => rankValue(c.rank)).reduce((a, b) => a + b, 0);
    if (cards.length >= 5) {
        // Evaluate 5-card hands
        if (counts[0] === 4) {
            ranking = HandRanking.FourOfAKind;
            rankName = 'Four of a Kind';
            score = 7000 + rankValue(cardsSorted[0].rank) * 100;
        }
        else if (counts[0] === 3 && counts[1] === 2) {
            ranking = HandRanking.FullHouse;
            rankName = 'Full House';
            score = 6000 + rankValue(cardsSorted[0].rank) * 100;
        }
        else if (isFlush(cards)) {
            if (isStraight(cards)) {
                const isRoyal = cards.some(c => c.rank === 'A') &&
                    cards.some(c => c.rank === 'K') &&
                    cards.some(c => c.rank === 'Q') &&
                    cards.some(c => c.rank === 'J') &&
                    cards.some(c => c.rank === 'T');
                if (isRoyal) {
                    ranking = HandRanking.RoyalFlush;
                    rankName = 'Royal Flush';
                    score = 9000;
                }
                else {
                    ranking = HandRanking.StraightFlush;
                    rankName = 'Straight Flush';
                    score = 8000 + Math.max(...cardsSorted.map(c => rankValue(c.rank)));
                }
            }
            else {
                ranking = HandRanking.Flush;
                rankName = 'Flush';
                score = 5000 + Math.max(...cardsSorted.map(c => rankValue(c.rank)));
            }
        }
        else if (isStraight(cards)) {
            ranking = HandRanking.Straight;
            rankName = 'Straight';
            score = 4000 + Math.max(...cardsSorted.map(c => rankValue(c.rank)));
        }
        else if (counts[0] === 3) {
            ranking = HandRanking.ThreeOfAKind;
            rankName = 'Three of a Kind';
            score = 3000 + rankValue(cardsSorted[0].rank) * 100;
        }
        else if (counts[0] === 2 && counts[1] === 2) {
            ranking = HandRanking.TwoPair;
            rankName = 'Two Pair';
            score = 2000 + Math.max(rankValue(cardsSorted[0].rank), rankValue(cardsSorted[2].rank)) * 100;
        }
        else if (counts[0] === 2) {
            ranking = HandRanking.Pair;
            rankName = 'Pair';
            score = 1000 + rankValue(cardsSorted[0].rank) * 100;
        }
    }
    else if (cards.length === 3) {
        // Evaluate 3-card hands (front hand)
        if (counts[0] === 3) {
            ranking = HandRanking.ThreeOfAKind;
            rankName = 'Three of a Kind';
            score = 3000 + rankValue(cardsSorted[0].rank) * 100;
        }
        else if (counts[0] === 2) {
            ranking = HandRanking.Pair;
            rankName = 'Pair';
            score = 1000 + rankValue(cardsSorted[0].rank) * 100;
        }
        else {
            ranking = HandRanking.HighCard;
            rankName = 'High Card';
            score = Math.max(...cardsSorted.map(c => rankValue(c.rank)));
        }
    }
    return {
        ranking,
        rankName,
        cards: cardsSorted,
        score,
        isValid: true,
    };
}
/**
 * Validate a complete three-hand arrangement
 *
 * Chinese Poker constraint: Front hand <= Middle hand <= Bottom hand
 * This means the front hand must not be stronger than the middle hand,
 * and the middle hand must not be stronger than the bottom hand.
 *
 * If this constraint is violated, the hand is "fouled" and loses points.
 */
export function validateArrangement(frontCards, middleCards, bottomCards) {
    const violations = [];
    // Validate hand sizes
    if (frontCards.length !== 3) {
        violations.push(`Front hand must have exactly 3 cards, got ${frontCards.length}`);
    }
    if (middleCards.length !== 5) {
        violations.push(`Middle hand must have exactly 5 cards, got ${middleCards.length}`);
    }
    if (bottomCards.length !== 5) {
        violations.push(`Bottom hand must have exactly 5 cards, got ${bottomCards.length}`);
    }
    // Validate total cards
    if (frontCards.length + middleCards.length + bottomCards.length !== 13) {
        violations.push('Total cards must be exactly 13');
    }
    // Evaluate each hand
    const front = evaluateHand(frontCards);
    const middle = evaluateHand(middleCards);
    const bottom = evaluateHand(bottomCards);
    // Validate ordering constraint: Front <= Middle <= Bottom
    if (front.score > middle.score) {
        violations.push(`Front hand (${front.rankName}) is stronger than Middle hand (${middle.rankName})`);
    }
    if (middle.score > bottom.score) {
        violations.push(`Middle hand (${middle.rankName}) is stronger than Bottom hand (${bottom.rankName})`);
    }
    const isValid = violations.length === 0;
    const totalPoints = front.score + middle.score + bottom.score;
    return {
        front,
        middle,
        bottom,
        isValid,
        violations,
        totalPoints,
    };
}
/**
 * Calculate game points based on Chinese Poker scoring rules
 *
 * Scoring system:
 * - Winning all three hands ("sweep"): +6 points
 * - Winning two hands: +1 point per winning hand
 * - Winning one hand: +1 point
 * - Losing all hands or fouling: -3 points
 *
 * Additional bonuses (variant rules):
 * - Natural 8 (special hand): +1 point
 * - Pair plus (specific combinations): +1 point
 *
 * This is a simplified implementation. Full variant rules may apply
 * depending on house rules.
 */
export function calculatePoints(playerArrangement, opponentArrangement) {
    let playerPoints = 0;
    let opponentPoints = 0;
    // Check for fouled hands (automatic loss)
    if (!playerArrangement.isValid) {
        return {
            playerPoints: -3,
            opponentPoints: 3,
            breakdown: 'Player fouled hand (Front > Middle or Middle > Bottom)',
        };
    }
    if (!opponentArrangement.isValid) {
        return {
            playerPoints: 3,
            opponentPoints: -3,
            breakdown: 'Opponent fouled hand (Front > Middle or Middle > Bottom)',
        };
    }
    // Count winning hands
    let playerWins = 0;
    if (playerArrangement.front.score > opponentArrangement.front.score)
        playerWins++;
    if (playerArrangement.middle.score > opponentArrangement.middle.score)
        playerWins++;
    if (playerArrangement.bottom.score > opponentArrangement.bottom.score)
        playerWins++;
    // Award points based on wins
    if (playerWins === 3) {
        playerPoints = 6; // Sweep bonus
    }
    else {
        playerPoints = playerWins;
    }
    opponentPoints = (3 - playerWins);
    if (opponentPoints === 3) {
        opponentPoints = 6; // Opponent sweep bonus
    }
    const breakdown = `Player: ${playerWins}/3 hands won (${playerPoints} points), Opponent: ${3 - playerWins}/3 hands won (${opponentPoints} points)`;
    return {
        playerPoints,
        opponentPoints,
        breakdown,
    };
}
/**
 * Format a hand for display
 */
export function formatHand(cards) {
    return cards.map(card => {
        const suitSymbol = card.suit === 'H' ? '♥' : card.suit === 'D' ? '♦' : card.suit === 'C' ? '♣' : '♠';
        return `${card.rank}${suitSymbol}`;
    }).join(' ');
}
/**
 * Format a complete arrangement for display
 */
export function formatArrangement(evaluation) {
    return `
Front (3 cards): ${formatHand(evaluation.front.cards)} - ${evaluation.front.rankName}
Middle (5 cards): ${formatHand(evaluation.middle.cards)} - ${evaluation.middle.rankName}
Bottom (5 cards): ${formatHand(evaluation.bottom.cards)} - ${evaluation.bottom.rankName}
Valid: ${evaluation.isValid ? '✓' : '✗'}
${!evaluation.isValid ? `Violations: ${evaluation.violations.join(', ')}` : ''}
Total Points: ${evaluation.totalPoints}
  `.trim();
}
