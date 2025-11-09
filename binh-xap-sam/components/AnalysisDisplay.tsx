
import React from 'react';
import { AnalysisResult } from '../types';
import HandDisplay from './HandDisplay';
import { RetryIcon } from './Icons';

interface AnalysisDisplayProps {
  result: AnalysisResult;
  onReset: () => void;
  ev?: number;              // Monte-Carlo EV
  royalties?: number;       // Total royalties
  candidates?: Array<{     // Alternative candidates with EV
    front: { cards: string[] };
    middle: { cards: string[] };
    back: { cards: string[] };
    ev?: number;
    royalties: number;
    foul: boolean;
    rationale: string;
  }>;
}

const AnalysisDisplay: React.FC<AnalysisDisplayProps> = ({ result, onReset, ev, royalties, candidates }) => {
  return (
    <div className="w-full animate-fade-in">
        <h2 className="text-3xl font-bold text-center text-gold-accent mb-6">Optimal Hand Arrangement</h2>
        <div className="space-y-6 mb-8">
            <HandDisplay title="Back Hand (Chi Cuối)" hand={result.backHand} />
            <HandDisplay title="Middle Hand (Chi Giữa)" hand={result.middleHand} />
            <HandDisplay title="Front Hand (Chi Đầu)" hand={result.frontHand} />
        </div>
        
        {/* EV and Royalties Stats */}
        {(ev !== undefined || royalties !== undefined) && (
          <div className="bg-emerald-600/60 p-4 rounded-lg shadow-inner mb-4">
            <h3 className="text-xl font-bold text-gold-accent mb-2">Performance Metrics</h3>
            <div className="grid grid-cols-2 gap-4">
              {ev !== undefined && (
                <div>
                  <span className="text-light-slate text-sm">Expected Value (EV):</span>
                  <span className={`text-lg font-bold ml-2 ${ev >= 0 ? 'text-emerald-300' : 'text-rose-300'}`}>
                    {ev.toFixed(2)} units
                  </span>
                </div>
              )}
              {royalties !== undefined && (
                <div>
                  <span className="text-light-slate text-sm">Royalties:</span>
                  <span className="text-lg font-bold ml-2 text-gold-accent">
                    +{royalties} points
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
        
        <div className="bg-royal-blue/60 p-4 rounded-lg shadow-inner">
            <h3 className="text-xl font-bold text-gold-accent mb-2">AI Strategist's Reasoning</h3>
            <p className="text-light-slate whitespace-pre-wrap leading-relaxed">
                {result.reasoning}
            </p>
        </div>
        
        {/* Alternative Candidates */}
        {candidates && candidates.length > 0 && (
          <div className="mt-6 bg-royal-blue/40 p-4 rounded-lg shadow-md">
            <h3 className="text-xl font-bold text-gold-accent mb-3">Alternative Arrangements</h3>
            <div className="space-y-3">
              {candidates.slice(0, 3).map((cand, idx) => (
                <div key={idx} className="bg-royal-blue/60 p-3 rounded-md">
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-gold-accent font-semibold">Option {idx + 2}</span>
                    {cand.ev !== undefined && (
                      <span className={`text-sm font-bold ${cand.ev >= 0 ? 'text-emerald-300' : 'text-rose-300'}`}>
                        EV: {cand.ev.toFixed(2)}
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-light-slate mb-1">
                    Royalties: +{cand.royalties} | {cand.foul ? '⚠️ Foul' : '✓ Valid'}
                  </div>
                  <div className="text-xs text-light-slate italic">{cand.rationale}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        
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
