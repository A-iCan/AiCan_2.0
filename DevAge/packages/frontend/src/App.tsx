import { useState } from 'react';
import CardSelector from './components/CardSelector';
import HandDisplay from './components/HandDisplay';
import AnalysisPanel from './components/AnalysisPanel';
import LoadingIndicator from './components/LoadingIndicator';
import { analyzeHand } from './services/OptimizationService';

export default function App() {
  const [selectedCards, setSelectedCards] = useState<string[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async () => {
    if (selectedCards.length !== 13) {
      setError('Please select exactly 13 cards');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result = await analyzeHand(selectedCards, {
        explain: true,
        includeEV: true,
        evSamples: 100
      });
      setAnalysis(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setSelectedCards([]);
    setAnalysis(null);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 text-white p-8">
      <div className="max-w-7xl mx-auto">
        <header className="text-center mb-12">
          <h1 className="text-5xl font-bold mb-3 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-emerald-400">
            BXS Helper
          </h1>
          <p className="text-slate-300 text-lg">
            Chinese Poker Assistant - AI-Powered Strategy & Analysis
          </p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="space-y-6">
            <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-slate-700">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span className="text-blue-400">🎴</span>
                Select Your 13 Cards
                <span className="text-sm font-normal text-slate-400 ml-auto">
                  ({selectedCards.length}/13)
                </span>
              </h2>

              <CardSelector
                selectedCards={selectedCards}
                onSelect={setSelectedCards}
              />

              {error && (
                <div className="mt-4 p-4 bg-red-500/20 border border-red-500 rounded-lg text-red-200">
                  {error}
                </div>
              )}

              <div className="flex gap-4 mt-6">
                <button
                  onClick={handleAnalyze}
                  disabled={selectedCards.length !== 13 || loading}
                  className="flex-1 py-3 px-6 bg-gradient-to-r from-blue-500 to-emerald-500 hover:from-blue-600 hover:to-emerald-600 disabled:from-slate-600 disabled:to-slate-600 disabled:cursor-not-allowed rounded-lg font-semibold transition-all shadow-lg"
                >
                  {loading ? 'Analyzing...' : 'Analyze Hand'}
                </button>
                <button
                  onClick={handleReset}
                  disabled={loading}
                  className="py-3 px-6 bg-slate-700 hover:bg-slate-600 disabled:bg-slate-800 disabled:cursor-not-allowed rounded-lg font-semibold transition-all"
                >
                  Reset
                </button>
              </div>
            </div>

            {selectedCards.length > 0 && (
              <HandDisplay cards={selectedCards} title="Selected Cards" />
            )}
          </div>

          <div>
            {loading && (
              <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-12 border border-slate-700 text-center">
                <LoadingIndicator label="Analyzing your hand..." />
                <p className="mt-4 text-slate-400">
                  Running AI analysis with latest stats & math...
                </p>
              </div>
            )}

            {!loading && analysis && (
              <AnalysisPanel analysis={analysis} />
            )}

            {!loading && !analysis && (
              <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-12 border border-slate-700 text-center">
                <div className="text-6xl mb-4">🎯</div>
                <h3 className="text-xl font-semibold text-slate-300 mb-2">
                  Ready to Analyze
                </h3>
                <p className="text-slate-400">
                  Select 13 cards and click "Analyze Hand" to get optimal arrangement with AI insights
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
