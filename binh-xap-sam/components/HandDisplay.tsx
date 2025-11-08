
import React from 'react';
import Card from './Card';
import { Hand } from '../types';

interface HandDisplayProps {
  title: string;
  hand: Hand;
}

const HandDisplay: React.FC<HandDisplayProps> = ({ title, hand }) => {
  return (
    <div className="bg-royal-blue/60 p-4 rounded-lg shadow-inner w-full">
      <h3 className="text-lg font-bold text-gold-accent mb-1">{title}</h3>
      <p className="text-sm text-light-slate mb-3 font-semibold">{hand.handType}</p>
      <div className="flex flex-wrap justify-center sm:justify-start gap-2">
        {hand.cards.map((card, index) => (
          <Card key={`${card}-${index}`} card={card} />
        ))}
      </div>
    </div>
  );
};

export default HandDisplay;
