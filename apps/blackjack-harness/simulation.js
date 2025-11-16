// AA/KK Blackjack Simulation Engine
// High-precision EV calculation for Splitting vs. Playing the pair.

// --- Constants and Configuration ---
const SIMULATIONS = 1000000;
const DECKS = 6;
const DEALER_STANDS_ON_SOFT_17 = true;
const BLACKJACK_PAYOUT = 1.5; // 3:2 payout

const RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
const SUITS = ['H', 'D', 'C', 'S']; // Suits are now used to create a realistic deck

// --- Core Blackjack Logic (from main.js) ---

function cardValue(rank) {
  if (rank === 'A') return 11;
  if ('TJQK'.includes(rank)) return 10;
  return parseInt(rank, 10);
}

function handValue(cards) {
  let total = 0, aces = 0;
  for (const card of cards) {
    const rank = card[0];
    total += cardValue(rank);
    if (rank === 'A') aces++;
  }
  while (total > 21 && aces > 0) {
    total -= 10;
    aces--;
  }
  return total;
}

// --- Simulation Engine ---

function createDeck() {
  const deck = [];
  for (let i = 0; i < DECKS; i++) {
    for (const suit of SUITS) {
        for (const rank of RANKS) {
            deck.push(rank + suit);
        }
    }
  }
  return deck;
}

function shuffle(deck) {
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  return deck;
}

function removeCards(deck, cardsToRemove) {
    for (const card of cardsToRemove) {
        const index = deck.indexOf(card);
        if (index > -1) {
            deck.splice(index, 1);
        }
    }
    return deck;
}

// Player follows basic strategy: stand on 12+ vs dealer 6 or less, otherwise stand on 17+. Hit otherwise.
function playPlayerHand(hand, dealerUpCard, deck) {
    let currentHand = [...hand];
    while (handValue(currentHand) < 21) {
        const score = handValue(currentHand);
        const dealerUpRank = dealerUpCard[0];
        const dealerScore = cardValue(dealerUpRank);

        // Simplified Basic Strategy
        if (score >= 17) break; // Stand on 17+
        if (score >= 12 && dealerScore <= 6) break; // Stand on 12-16 vs dealer bust card

        if (deck.length > 0) currentHand.push(deck.pop());
        else break; // No more cards
    }
    return currentHand;
}

function playDealerHand(hand, deck) {
    let currentHand = [...hand];
    while (handValue(currentHand) < 17 || (handValue(currentHand) === 17 && !DEALER_STANDS_ON_SOFT_17 && currentHand.some(c=>c[0]==='A'))) {
        if (deck.length > 0) currentHand.push(deck.pop());
        else break; // No more cards
    }
    return currentHand;
}

function getOutcome(playerScore, dealerScore, playerHand) {
    if (playerScore === 21 && playerHand.length === 2 && dealerScore !== 21) return BLACKJACK_PAYOUT;
    if (playerScore > 21) return -1; // Player busts
    if (dealerScore > 21) return 1;  // Dealer busts
    if (playerScore > dealerScore) return 1; // Player wins
    if (playerScore < dealerScore) return -1; // Dealer wins
    return 0; // Push
}

// --- Strategy Implementations ---

function runSplittingSimulation(pairRank, blockers = []) {
  let totalEV = 0;

  for (let i = 0; i < SIMULATIONS; i++) {
    let deck = createDeck();
    const playerCards = [pairRank + 'H', pairRank + 'S'];
    removeCards(deck, [...playerCards, ...blockers]);
    deck = shuffle(deck);

    // Initial deal for split
    const hand1 = [playerCards[0], deck.pop()];
    const hand2 = [playerCards[1], deck.pop()];
    const dealerHand = [deck.pop(), deck.pop()];

    // Play hands
    const finalHand1 = playPlayerHand(hand1, dealerHand[0], deck);
    const finalHand2 = playPlayerHand(hand2, dealerHand[0], deck);
    const finalDealerHand = playDealerHand(dealerHand, deck);

    const score1 = handValue(finalHand1);
    const score2 = handValue(finalHand2);
    const dealerScore = handValue(finalDealerHand);

    totalEV += getOutcome(score1, dealerScore, finalHand1);
    totalEV += getOutcome(score2, dealerScore, finalHand2);
  }

  return totalEV / SIMULATIONS;
}

// "Stacking" is interpreted as playing the pair as a single hand.
function runStackingSimulation(pairRank, blockers = []) {
    let totalEV = 0;

    for (let i = 0; i < SIMULATIONS; i++) {
        let deck = createDeck();
        const playerCards = [pairRank + 'H', pairRank + 'S'];
        removeCards(deck, [...playerCards, ...blockers]);
        deck = shuffle(deck);

        // Initial deal
        const playerHand = [...playerCards];
        const dealerHand = [deck.pop(), deck.pop()];

        // Play hand
        const finalPlayerHand = playPlayerHand(playerHand, dealerHand[0], deck);
        const finalDealerHand = playDealerHand(dealerHand, deck);

        const playerScore = handValue(finalPlayerHand);
        const dealerScore = handValue(finalDealerHand);

        totalEV += getOutcome(playerScore, dealerScore, finalPlayerHand);
    }

    return totalEV / SIMULATIONS;
}


// --- Main Execution ---

function main() {
  console.log('--- AA/KK Blackjack Simulation (Corrected) ---');
  console.log(`Running ${SIMULATIONS} simulations per scenario...`);

  const blockers = ['AD', 'AC']; // Example: two other Aces are blockers

  // --- AA Scenarios ---
  console.log('\nSimulating AA...');
  const ev_aa_split_no_blockers = runSplittingSimulation('A');
  const ev_aa_stack_no_blockers = runStackingSimulation('A');
  const ev_aa_split_blockers = runSplittingSimulation('A', blockers);
  const ev_aa_stack_blockers = runStackingSimulation('A', blockers);

  // --- KK Scenarios ---
  console.log('Simulating KK...');
  const ev_kk_split_no_blockers = runSplittingSimulation('K');
  const ev_kk_stack_no_blockers = runStackingSimulation('K');
  const ev_kk_split_blockers = runSplittingSimulation('K', blockers);
  const ev_kk_stack_blockers = runStackingSimulation('K', blockers);

  // --- Results ---
  console.log('\n--- Results (EV in units) ---');
  console.log('Hand | Strategy  | Blockers | EV');
  console.log('------------------------------------');
  console.log(` AA  | Splitting | No       | ${ev_aa_split_no_blockers.toFixed(4)}`);
  console.log(` AA  | Stacking  | No       | ${ev_aa_stack_no_blockers.toFixed(4)}`);
  console.log(` AA  | Splitting | Yes      | ${ev_aa_split_blockers.toFixed(4)}`);
  console.log(` AA  | Stacking  | Yes      | ${ev_aa_stack_blockers.toFixed(4)}`);
  console.log('------------------------------------');
  console.log(` KK  | Splitting | No       | ${ev_kk_split_no_blockers.toFixed(4)}`);
  console.log(` KK  | Stacking  | No       | ${ev_kk_stack_no_blockers.toFixed(4)}`);
  console.log(` KK  | Splitting | Yes      | ${ev_kk_split_blockers.toFixed(4)}`);
  console.log(` KK  | Stacking  | Yes      | ${ev_kk_stack_blockers.toFixed(4)}`);
}

main();
