
import React from 'react';
import { AnalysisResult } from '../types';
import HandDisplay from './HandDisplay';
import { RetryIcon } from './Icons';

interface AnalysisDisplayProps {
  result: AnalysisResult;
  onReset: () => void;
}

const AnalysisDisplay: React.FC<AnalysisDisplayProps> = ({ result, onReset }) => {
  return (
    <div className="w-full animate-fade-in">
        <h2 className="text-3xl font-bold text-center text-gold-accent mb-6">Optimal Hand Arrangement</h2>
        <div className="space-y-6 mb-8">
            <HandDisplay title="Back Hand (Chi Cuối)" hand={result.backHand} />
            <HandDisplay title="Middle Hand (Chi Giữa)" hand={result.middleHand} />
            <HandDisplay title="Front Hand (Chi Đầu)" hand={result.frontHand} />
        </div>
        <div className="bg-royal-blue/60 p-4 rounded-lg shadow-inner">
            <h3 className="text-xl font-bold text-gold-accent mb-2">AI Strategist's Reasoning</h3>
            <p className="text-light-slate whitespace-pre-wrap leading-relaxed">
                {result.reasoning}
            </p>
        </div>
        <div className="text-center mt-8">
            <button
                onClick={onReset}
                className="flex items-center justify-center mx-auto px-6 py-3 bg-gold-accent text-royal-blue font-bold rounded-lg shadow-md hover:bg-yellow-500 transition-colors duration-300"
            >
                <RetryIcon className="w-5 h-5 mr-2" />
                Analyze Another Hand
            </button>
        </div>
    </div>
  );
};

export default AnalysisDisplay;
