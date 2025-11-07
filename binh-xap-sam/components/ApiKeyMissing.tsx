import React from 'react';

interface ApiKeyMissingProps {
  isProduction: boolean;
}

const ApiKeyMissing: React.FC<ApiKeyMissingProps> = ({ isProduction }) => {
  return (
    <div className="min-h-screen bg-royal-blue flex items-center justify-center p-4">
      <div className="max-w-2xl w-full bg-navy-blue rounded-lg shadow-xl p-8 border border-gold-accent">
        <div className="text-center mb-6">
          <h1 className="text-4xl font-bold text-gold-accent mb-2">🔑 Configuration Required</h1>
          <p className="text-light-slate text-lg">
            The Binh Xap Sam AI application needs to be configured.
          </p>
        </div>

        <div className="bg-royal-blue rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gold-accent mb-3">Missing: Gemini API Key</h2>
          <p className="text-white-smoke mb-4">
            This application uses Google Gemini AI to provide optimal Chinese Poker strategy.
            An API key is required to enable AI features.
          </p>

          {isProduction ? (
            <div className="bg-red-900 bg-opacity-20 border border-red-500 rounded p-4">
              <p className="text-red-300 font-semibold mb-2">
                Production Configuration Missing
              </p>
              <p className="text-red-200 text-sm">
                The administrator needs to add the <code className="bg-gray-800 px-2 py-1 rounded">VITE_GEMINI_API_KEY</code> environment variable in the Vercel dashboard.
              </p>
            </div>
          ) : (
            <div className="bg-yellow-900 bg-opacity-20 border border-yellow-500 rounded p-4">
              <p className="text-yellow-300 font-semibold mb-2">
                Development Configuration Missing
              </p>
              <p className="text-yellow-200 text-sm">
                Create a <code className="bg-gray-800 px-2 py-1 rounded">.env.local</code> file with:
              </p>
              <pre className="mt-2 bg-gray-900 text-green-400 p-3 rounded text-xs overflow-x-auto">
VITE_GEMINI_API_KEY=your_api_key_here
              </pre>
            </div>
          )}
        </div>

        <div className="space-y-4 mb-6">
          <h3 className="text-lg font-semibold text-gold-accent">What You Can Do:</h3>
          <ul className="list-disc list-inside text-light-slate space-y-2">
            <li>Contact the system administrator to configure the API key</li>
            <li>Get a Gemini API key from <a href="https://makersuite.google.com/app/apikey" target="_blank" rel="noopener noreferrer" className="text-gold-accent hover:underline">Google AI Studio</a></li>
            {!isProduction && <li>Set the <code className="bg-gray-800 px-1 rounded">VITE_GEMINI_API_KEY</code> environment variable</li>}
            <li>Use the rule-based strategy mode (coming soon)</li>
          </ul>
        </div>

        <div className="bg-royal-blue rounded-lg p-6 mb-6">
          <h3 className="text-lg font-semibold text-gold-accent mb-3">🎮 About Binh Xap Sam</h3>
          <p className="text-light-slate mb-2">
            Binh Xap Sam (Vietnamese Chinese Poker) is a card game where players arrange 13 cards into three hands:
          </p>
          <ul className="list-disc list-inside text-light-slate space-y-1 ml-4">
            <li><strong className="text-white-smoke">Front (3 cards):</strong> Weakest hand</li>
            <li><strong className="text-white-smoke">Middle (5 cards):</strong> Medium strength hand</li>
            <li><strong className="text-white-smoke">Bottom (5 cards):</strong> Strongest hand</li>
          </ul>
          <p className="text-light-slate mt-3">
            The goal is to beat your opponent's corresponding hands while maintaining proper hand rankings.
          </p>
        </div>

        {isProduction && (
          <div className="text-center">
            <button
              onClick={() => window.location.reload()}
              className="px-6 py-3 bg-gold-accent text-royal-blue font-semibold rounded-lg hover:bg-yellow-400 transition-colors"
            >
              Reload Application
            </button>
          </div>
        )}

        <div className="mt-6 text-center text-sm text-light-slate">
          <p>Thank you for your patience while we configure the application.</p>
          <p className="mt-2">
            <a href="https://github.com/A-iCan/AiCan_2.0" target="_blank" rel="noopener noreferrer" className="text-gold-accent hover:underline">
              View Project on GitHub
            </a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default ApiKeyMissing;
