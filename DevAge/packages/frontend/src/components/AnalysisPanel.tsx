import HandDisplay from './HandDisplay';

interface AnalysisPanelProps {
  analysis: {
    best?: {
      back: any[];
      middle: any[];
      front: any[];
    };
    legal?: boolean;
    explanation?: string;
    ev?: {
      mean: number;
      sd: number;
      ci95: [number, number];
      pScoop: number;
      convergence: boolean;
    };
  };
}

function formatCard(card: any): string {
  if (typeof card === 'string') return card;
  // Convert engine format {r: 14, s: 'H'} to 'AH'
  const rankMap: Record<number, string> = {
    14: 'A', 13: 'K', 12: 'Q', 11: 'J', 10: 'T',
    9: '9', 8: '8', 7: '7', 6: '6', 5: '5', 4: '4', 3: '3', 2: '2'
  };
  return `${rankMap[card.r] || card.r}${card.s}`;
}

export default function AnalysisPanel({ analysis }: AnalysisPanelProps) {
  if (!analysis.best) {
    return null;
  }

  const back = analysis.best.back.map(formatCard);
  const middle = analysis.best.middle.map(formatCard);
  const front = analysis.best.front.map(formatCard);

  return (
    <div className="space-y-6">
      <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-emerald-500/50">
        <div className="flex items-center gap-3 mb-4">
          <span className="text-3xl">🎯</span>
          <div>
            <h2 className="text-2xl font-bold text-emerald-400">Optimal Arrangement</h2>
            <p className="text-sm text-slate-400">
              {analysis.legal ? '✅ Legal arrangement' : '⚠️ Check arrangement'}
            </p>
          </div>
        </div>

        <HandDisplay
          cards={[]}
          rows={{ back, middle, front }}
        />
      </div>

      {analysis.explanation && (
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-slate-700">
          <div className="flex items-start gap-3">
            <span className="text-2xl">🤖</span>
            <div className="flex-1">
              <h3 className="text-lg font-semibold mb-2 text-blue-400">AI Explanation</h3>
              <p className="text-slate-300 leading-relaxed">{analysis.explanation}</p>
            </div>
          </div>
        </div>
      )}

      {analysis.ev && (
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-slate-700">
          <div className="flex items-start gap-3 mb-4">
            <span className="text-2xl">📊</span>
            <div>
              <h3 className="text-lg font-semibold text-purple-400">Expected Value Analysis</h3>
              <p className="text-xs text-slate-400">Statistical analysis vs random opponents</p>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-700/50 rounded-lg p-4">
              <div className="text-sm text-slate-400 mb-1">Expected Value</div>
              <div className="text-2xl font-bold">
                {analysis.ev.mean > 0 ? '+' : ''}{analysis.ev.mean.toFixed(2)}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                ± {analysis.ev.sd.toFixed(2)}
              </div>
            </div>

            <div className="bg-slate-700/50 rounded-lg p-4">
              <div className="text-sm text-slate-400 mb-1">Scoop Probability</div>
              <div className="text-2xl font-bold text-emerald-400">
                {(analysis.ev.pScoop * 100).toFixed(1)}%
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Win all rows
              </div>
            </div>

            <div className="bg-slate-700/50 rounded-lg p-4">
              <div className="text-sm text-slate-400 mb-1">95% Confidence</div>
              <div className="text-sm font-mono">
                [{analysis.ev.ci95[0].toFixed(2)}, {analysis.ev.ci95[1].toFixed(2)}]
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Range
              </div>
            </div>

            <div className="bg-slate-700/50 rounded-lg p-4">
              <div className="text-sm text-slate-400 mb-1">Convergence</div>
              <div className="text-2xl">
                {analysis.ev.convergence ? '✅' : '⏳'}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {analysis.ev.convergence ? 'Stable' : 'Estimating'}
              </div>
            </div>
          </div>

          <div className="mt-4 p-3 bg-slate-700/30 rounded-lg">
            <p className="text-xs text-slate-400">
              <strong>Interpretation:</strong> {' '}
              {analysis.ev.mean > 2
                ? 'Strong positive EV - this is an excellent hand!'
                : analysis.ev.mean > 0
                ? 'Positive EV - you have an advantage with this arrangement.'
                : analysis.ev.mean > -2
                ? 'Slightly negative EV - competitive hand but be cautious.'
                : 'Negative EV - this hand is challenging.'}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
