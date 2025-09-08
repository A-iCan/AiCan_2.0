import React from 'react';

interface SuggestionChipProps {
  text: string;
  onClick: () => void;
}

const SuggestionChip: React.FC<SuggestionChipProps> = ({ text, onClick }) => {
  return (
    <button
      onClick={onClick}
      className="flex-shrink-0 px-4 py-2 bg-gray-200 text-blue-600 rounded-full text-sm font-medium hover:bg-gray-300/70 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500"
    >
      {text}
    </button>
  );
};

export default SuggestionChip;
