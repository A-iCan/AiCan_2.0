import React, { useState } from 'react';
import { Card, Rank, Suit } from '../types';

interface ManualCardInputProps {
  isOpen: boolean;
  manualCards: (Card & { id: string; timestamp: number })[];
  onAddCard: (card: Card) => void;
  onRemoveCard: (cardId: string) => void;
  onClearCards: () => void;
  onConfirm: () => void;
  onClose: () => void;
}

const RANKS: Rank[] = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
const SUITS: { value: Suit; symbol: string; name: string }[] = [
  { value: 'H', symbol: '♥', name: 'Hearts' },
  { value: 'D', symbol: '♦', name: 'Diamonds' },
  { value: 'C', symbol: '♣', name: 'Clubs' },
  { value: 'S', symbol: '♠', name: 'Spades' },
];

const ManualCardInput: React.FC<ManualCardInputProps> = ({
  isOpen,
  manualCards,
  onAddCard,
  onRemoveCard,
  onClearCards,
  onConfirm,
  onClose,
}) => {
  const [selectedRank, setSelectedRank] = useState<Rank | ''>('');
  const [selectedSuit, setSelectedSuit] = useState<Suit | ''>('');

  const handleAddCard = () => {
    if (selectedRank && selectedSuit) {
      onAddCard({
        rank: selectedRank as Rank,
        suit: selectedSuit as Suit,
      });
      setSelectedRank('');
      setSelectedSuit('');
    }
  };

  const handleRankClick = (rank: Rank) => {
    setSelectedRank(rank);
    // Auto-advance: if suit already selected, add card immediately
    if (selectedSuit) {
      onAddCard({
        rank: rank,
        suit: selectedSuit as Suit,
      });
      setSelectedRank('');
      setSelectedSuit('');
    }
  };

  const handleSuitClick = (suit: Suit) => {
    setSelectedSuit(suit);
    // Auto-advance: if rank already selected, add card immediately
    if (selectedRank) {
      onAddCard({
        rank: selectedRank as Rank,
        suit: suit,
      });
      setSelectedRank('');
      setSelectedSuit('');
    }
  };

  const handleConfirm = () => {
    onConfirm();
    onClose();
  };

  const handleGenerateRandom = () => {
    // Clear existing cards first
    onClearCards();

    // Create a deck of all 52 cards
    const deck: Card[] = [];
    for (const rank of RANKS) {
      for (const suit of SUITS) {
        deck.push({ rank, suit: suit.value });
      }
    }

    // Shuffle the deck using Fisher-Yates algorithm
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }

    // Take first 13 cards
    for (let i = 0; i < 13; i++) {
      onAddCard(deck[i]);
    }
  };

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-navy-blue rounded-lg shadow-2xl max-w-4xl w-full max-h-[90vh] border-2 border-gold-accent overflow-hidden flex flex-col">
        
        {/* ========== HEADER ========== */}
        <div className="bg-royal-blue px-6 py-4 border-b border-gold-accent/30 flex-shrink-0">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-3xl font-bold text-gold-accent">Quick Card Entry</h2>
              <p className="text-sm text-light-slate mt-1">
                Click any rank + any suit = instant add! ⚡
              </p>
            </div>
            <button
              onClick={onClose}
              className="text-light-slate hover:text-gold-accent text-3xl font-bold transition-colors"
            >
              ✕
            </button>
          </div>
        </div>

        {/* ========== MAIN CONTENT ========== */}
        <div className="p-6 space-y-6 overflow-y-auto flex-1">
          
          {/* SECTION 1: Your Hand (Cards Preview) */}
          <div className="bg-royal-blue/50 rounded-lg p-4 border border-gold-accent/20">
            <div className="flex justify-between items-center mb-3">
              <h3 className="text-lg font-bold text-gold-accent">
                Your Hand ({manualCards.length}/13)
              </h3>
              {manualCards.length === 13 && (
                <span className="text-green-400 text-sm font-bold animate-pulse">
                  ✓ Complete! Ready to analyze
                </span>
              )}
              {manualCards.length > 0 && manualCards.length < 13 && (
                <span className="text-yellow-400 text-sm font-semibold">
                  Need {13 - manualCards.length} more
                </span>
              )}
            </div>
            
            {manualCards.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {manualCards.map((card) => (
                  <div
                    key={card.id}
                    className={`relative group font-bold px-4 py-3 rounded-lg text-lg transition-all shadow-md ${
                      card.suit === 'H' || card.suit === 'D'
                        ? 'bg-red-600 text-white'
                        : 'bg-gray-800 text-white'
                    }`}
                  >
                    <span>
                      {card.rank}
                      {card.suit === 'H' ? '♥' : card.suit === 'D' ? '♦' : card.suit === 'C' ? '♣' : '♠'}
                    </span>
                    <button
                      onClick={() => onRemoveCard(card.id)}
                      className="absolute -top-2 -right-2 bg-red-500 hover:bg-red-600 text-white rounded-full w-6 h-6 text-xs font-bold opacity-0 group-hover:opacity-100 transition-opacity shadow-lg"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-light-slate/50 italic">
                <div className="text-4xl mb-2">🃏</div>
                <p>No cards yet. Start clicking below!</p>
              </div>
            )}
          </div>

          {/* SECTION 2: Suit Selection (Top) */}
          <div>
            <label className="block text-base font-bold text-gold-accent mb-3 text-center">
              STEP 1: Choose Suit
              {selectedSuit && ` - ${selectedSuit === 'H' ? '♥ Hearts' : selectedSuit === 'D' ? '♦ Diamonds' : selectedSuit === 'C' ? '♣ Clubs' : '♠ Spades'} selected`}
            </label>
            <div className="grid grid-cols-4 gap-4">
              {SUITS.map((suit) => (
                <button
                  key={suit.value}
                  onClick={() => handleSuitClick(suit.value)}
                  className={`relative p-6 rounded-xl font-bold transition-colors ${
                    selectedSuit === suit.value
                      ? 'bg-gold-accent text-royal-blue shadow-2xl ring-4 ring-yellow-400'
                      : suit.value === 'H' || suit.value === 'D'
                      ? 'bg-red-900 text-red-100 hover:bg-red-800 shadow-lg border-2 border-red-700'
                      : 'bg-gray-900 text-gray-100 hover:bg-gray-800 shadow-lg border-2 border-gray-700'
                  }`}
                  style={{ minHeight: '120px' }}
                >
                  <div className="text-5xl mb-2">{suit.symbol}</div>
                  <div className="text-sm font-semibold">{suit.name}</div>
                  {selectedSuit === suit.value && (
                    <div className="absolute top-2 right-2 text-2xl">✓</div>
                  )}
                </button>
              ))}
            </div>
          </div>

          {/* SECTION 3: Rank Selection (Bottom) */}
          <div>
            <label className="block text-base font-bold text-gold-accent mb-3 text-center">
              STEP 2: Choose Rank
              {selectedRank && ` - ${selectedRank} selected`}
            </label>
            <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-3">
              {RANKS.map((rank) => (
                <button
                  key={rank}
                  onClick={() => handleRankClick(rank)}
                  className={`py-6 px-4 font-bold text-xl rounded-xl transition-colors ${
                    selectedRank === rank
                      ? 'bg-gold-accent text-royal-blue shadow-2xl ring-4 ring-yellow-400'
                      : 'bg-royal-blue text-white hover:bg-blue-800 border-2 border-gold-accent/40 shadow-lg'
                  }`}
                  style={{ minHeight: '70px' }}
                >
                  {rank}
                </button>
              ))}
            </div>
          </div>

          {/* Quick Add Hint */}
          {(selectedRank || selectedSuit) && (
            <div className="text-center p-3 bg-gold-accent/10 rounded-lg border border-gold-accent/30">
              <p className="text-gold-accent font-semibold">
                {selectedRank && selectedSuit && '✨ Click another to add card!'}
                {selectedRank && !selectedSuit && `${selectedRank} selected - Now choose a suit →`}
                {!selectedRank && selectedSuit && `${selectedSuit === 'H' ? '♥' : selectedSuit === 'D' ? '♦' : selectedSuit === 'C' ? '♣' : '♠'} selected - Now choose a rank →`}
              </p>
            </div>
          )}

        </div>

        {/* ========== FOOTER ACTIONS ========== */}
        <div className="bg-royal-blue px-6 py-4 border-t border-gold-accent/30 flex-shrink-0">
          <div className="flex gap-3">
            <button
              onClick={handleGenerateRandom}
              className="px-6 py-3 bg-blue-600 text-white font-bold rounded-lg hover:bg-blue-500 transition-all shadow-md"
              title="Generate 13 random cards instantly"
            >
              🎲 Random Hand
            </button>
            {manualCards.length > 0 && (
              <button
                onClick={onClearCards}
                className="px-6 py-3 bg-gray-700 text-white font-bold rounded-lg hover:bg-gray-600 transition-all shadow-md"
              >
                🗑️ Clear All
              </button>
            )}
            <button
              onClick={handleConfirm}
              disabled={manualCards.length !== 13}
              className={`flex-1 px-8 py-4 font-bold rounded-lg transition-all shadow-xl text-lg ${
                manualCards.length === 13
                  ? 'bg-green-600 text-white hover:bg-green-500 animate-pulse ring-4 ring-green-400/50'
                  : 'bg-gray-600 text-gray-400 cursor-not-allowed opacity-60'
              }`}
            >
              {manualCards.length === 13
                ? '🎯 Analyze Hand Now!'
                : manualCards.length === 0
                ? 'Add 13 cards to continue'
                : `Add ${13 - manualCards.length} more card${13 - manualCards.length !== 1 ? 's' : ''}`
              }
            </button>
          </div>
          
          <p className="text-xs text-light-slate/60 text-center mt-3">
            💡 Pro tip: Click any order (rank → suit OR suit → rank) for instant add!
          </p>
        </div>

      </div>
    </div>
  );
};

export default ManualCardInput;
