import { useState } from 'react';

interface CardSelectorProps {
  selectedCards: string[];
  onSelect: (cards: string[]) => void;
}

const SUITS = ['H', 'D', 'C', 'S'] as const;
const SUIT_SYMBOLS = { H: '♥️', D: '♦️', C: '♣️', S: '♠️' };
const SUIT_COLORS = { H: 'text-red-500', D: 'text-red-500', C: 'text-slate-900', S: 'text-slate-900' };
const RANKS = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'] as const;

export default function CardSelector({ selectedCards, onSelect }: CardSelectorProps) {
  const [hoveredCard, setHoveredCard] = useState<string | null>(null);

  const toggleCard = (card: string) => {
    if (selectedCards.includes(card)) {
      onSelect(selectedCards.filter(c => c !== card));
    } else if (selectedCards.length < 13) {
      onSelect([...selectedCards, card]);
    }
  };

  return (
    <div className="space-y-4">
      {SUITS.map(suit => (
        <div key={suit} className="space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <span className={SUIT_COLORS[suit]}>{SUIT_SYMBOLS[suit]}</span>
            <span className="text-slate-400">
              {suit === 'H' ? 'Hearts' : suit === 'D' ? 'Diamonds' : suit === 'C' ? 'Clubs' : 'Spades'}
            </span>
          </div>
          <div className="grid grid-cols-13 gap-1.5">
            {RANKS.map(rank => {
              const card = `${rank}${suit}`;
              const isSelected = selectedCards.includes(card);
              const isHovered = hoveredCard === card;

              return (
                <button
                  key={card}
                  onClick={() => toggleCard(card)}
                  onMouseEnter={() => setHoveredCard(card)}
                  onMouseLeave={() => setHoveredCard(null)}
                  disabled={selectedCards.length >= 13 && !isSelected}
                  className={`
                    relative aspect-[3/4] rounded-lg font-bold text-sm transition-all
                    ${isSelected
                      ? 'bg-gradient-to-br from-blue-500 to-emerald-500 text-white scale-105 shadow-lg'
                      : 'bg-white text-slate-800 hover:scale-105 hover:shadow-md'
                    }
                    ${isSelected ? 'ring-2 ring-white' : ''}
                    ${selectedCards.length >= 13 && !isSelected ? 'opacity-30 cursor-not-allowed' : 'cursor-pointer'}
                    ${isHovered && !isSelected ? 'ring-2 ring-blue-400' : ''}
                  `}
                >
                  <div className="absolute inset-0 flex flex-col items-center justify-center gap-0.5">
                    <span>{rank}</span>
                    <span className={isSelected ? 'text-white' : SUIT_COLORS[suit]}>
                      {SUIT_SYMBOLS[suit]}
                    </span>
                  </div>
                  {isSelected && (
                    <div className="absolute -top-1 -right-1 w-5 h-5 bg-emerald-400 rounded-full flex items-center justify-center text-xs">
                      ✓
                    </div>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
