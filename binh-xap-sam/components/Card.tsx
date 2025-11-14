
import React from 'react';

interface CardProps {
  card: string; // e.g., "AS", "TC", "KD"
}

const suitMap: { [key: string]: { symbol: string; color: string } } = {
  S: { symbol: '♠', color: 'text-gray-800' },
  H: { symbol: '♥', color: 'text-red-600' },
  C: { symbol: '♣', color: 'text-gray-800' },
  D: { symbol: '♦', color: 'text-red-600' },
};

const Card: React.FC<CardProps> = ({ card }) => {
  if (card.length < 2) return null;

  const rank = card.slice(0, -1);
  const suitKey = card.slice(-1).toUpperCase();
  const suit = suitMap[suitKey];

  if (!suit) return null;

  return (
    <div className="bg-white-smoke rounded-md shadow-md w-16 h-24 flex flex-col justify-between p-1 border border-gray-300 transform transition-transform hover:-translate-y-1">
      <div className={`text-xl font-bold ${suit.color}`}>
        <span>{rank}</span>
        <span>{suit.symbol}</span>
      </div>
      <div className={`text-3xl font-bold self-center ${suit.color}`}>
        {suit.symbol}
      </div>
      <div className={`text-xl font-bold self-end transform rotate-180 ${suit.color}`}>
        <span>{rank}</span>
        <span>{suit.symbol}</span>
      </div>
    </div>
  );
};

export default Card;
