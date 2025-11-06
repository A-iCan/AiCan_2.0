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

  const handleConfirm = () => {
    onConfirm();
    onClose();
  };

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-navy-blue rounded-lg shadow-2xl p-6 max-w-md w-full border border-gold-accent">
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-2xl font-bold text-gold-accent">Manual Card Input</h2>
          <button
            onClick={onClose}
            className="text-light-slate hover:text-gold-accent text-2xl font-bold"
          >
            ✕
          </button>
        </div>

        {/* Card Selection */}
        <div className="mb-6">
          <p className="text-light-slate mb-3 text-sm">Select cards to add manually</p>
          <div className="grid grid-cols-2 gap-3 mb-4">
            {/* Rank Dropdown */}
            <div>
              <label className="block text-xs font-semibold text-gold-accent mb-1">Rank</label>
              <select
                value={selectedRank}
                onChange={(e) => setSelectedRank(e.target.value as Rank | '')}
                className="w-full px-3 py-2 bg-royal-blue border border-gold-accent rounded text-white text-sm"
              >
                <option value="">Select rank</option>
                {RANKS.map((rank) => (
                  <option key={rank} value={rank}>
                    {rank}
                  </option>
                ))}
              </select>
            </div>

            {/* Suit Dropdown */}
            <div>
              <label className="block text-xs font-semibold text-gold-accent mb-1">Suit</label>
              <select
                value={selectedSuit}
                onChange={(e) => setSelectedSuit(e.target.value as Suit | '')}
                className="w-full px-3 py-2 bg-royal-blue border border-gold-accent rounded text-white text-sm"
              >
                <option value="">Select suit</option>
                {SUITS.map((suit) => (
                  <option key={suit.value} value={suit.value}>
                    {suit.symbol} {suit.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Add Button */}
          <button
            onClick={handleAddCard}
            disabled={!selectedRank || !selectedSuit}
            className="w-full px-4 py-2 bg-gold-accent text-royal-blue font-bold rounded hover:bg-yellow-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-sm"
          >
            {selectedRank && selectedSuit ? `Add ${selectedRank}${selectedSuit === 'H' ? '♥' : selectedSuit === 'D' ? '♦' : selectedSuit === 'C' ? '♣' : '♠'}` : 'Add Card'}
          </button>
        </div>

        {/* Cards Preview */}
        {manualCards.length > 0 && (
          <div className="mb-6">
            <p className="text-xs font-semibold text-gold-accent mb-2">Cards to Add ({manualCards.length})</p>
            <div className="bg-royal-blue rounded p-3 border border-gold-accent/30 flex flex-wrap gap-2">
              {manualCards.map((card) => (
                <div
                  key={card.id}
                  className="bg-gold-accent text-royal-blue font-bold px-3 py-1 rounded flex items-center gap-2 text-sm"
                >
                  <span>
                    {card.rank}
                    {card.suit === 'H' ? '♥' : card.suit === 'D' ? '♦' : card.suit === 'C' ? '♣' : '♠'}
                  </span>
                  <button
                    onClick={() => onRemoveCard(card.id)}
                    className="text-xs font-bold hover:opacity-70"
                  >
                    ✕
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex gap-2">
          {manualCards.length > 0 && (
            <button
              onClick={onClearCards}
              className="flex-1 px-4 py-2 bg-gray-600 text-white font-bold rounded hover:bg-gray-700 transition-colors text-sm"
            >
              Clear All
            </button>
          )}
          <button
            onClick={handleConfirm}
            disabled={manualCards.length === 0}
            className="flex-1 px-4 py-2 bg-green-600 text-white font-bold rounded hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-sm"
          >
            Confirm & Add
          </button>
        </div>

        {/* Helper Text */}
        <p className="text-xs text-light-slate mt-4 text-center">
          These cards will be added to your hand and included in the AI analysis.
        </p>
      </div>
    </div>
  );
};

export default ManualCardInput;
