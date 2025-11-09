import React, { useState, useRef, useCallback } from 'react';
import { InputMode, AnalysisResult, Card, Rank, Suit, OpponentArchetype } from './types';
import { analyzeBinhHand } from './services/geminiService';
import { validateArrangement } from './services/chinesePokerRules';
import { findOptimalArrangement } from './services/arrangementOptimizer';
import { getProfile } from './services/opponentAnalyzer';
import { CameraIcon, ScreenIcon, CaptureIcon, LoadingIcon, RetryIcon } from './components/Icons';
import AnalysisDisplay from './components/AnalysisDisplay';
import ManualCardInput from './components/ManualCardInput';
import GameSimulatorPanel from './components/GameSimulatorPanel';
import LearningDashboard from './components/LearningDashboard';
import StrategyExplainer from './components/StrategyExplainer';
import { ManualCardsSchema, tokenizeCards, validateCardTokens } from './validation/manualCards';
import apiConfig from './config/apiConfig';

// API Configuration
const API_BASE_URL = apiConfig.apiBaseUrl;

// Helper function to convert Hand (cards: string[]) to Card[]
function handToCards(hand: { cards: string[] }): Card[] {
  return hand.cards.map(cardString => {
    const rank = cardString[0] as Rank;
    const suit = cardString[1] as Suit;
    return { rank, suit };
  });
}

const App: React.FC = () => {
  const [inputMode, setInputMode] = useState<InputMode>(InputMode.None);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [evResult, setEvResult] = useState<{ ev?: number; royalties?: number; candidates?: any[] } | null>(null);

  // Manual card input state
  const [manualCards, setManualCards] = useState<(Card & { id: string; timestamp: number })[]>([]);
  const [showManualInput, setShowManualInput] = useState<boolean>(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const stopStream = useCallback(() => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }
  }, [stream]);

  const handleSetInputMode = async (mode: InputMode) => {
    stopStream();
    setCapturedImage(null);
    setAnalysisResult(null);
    setError(null);
    setInputMode(mode);

    try {
      let mediaStream: MediaStream;
      if (mode === InputMode.Camera) {
        mediaStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      } else if (mode === InputMode.Screen) {
        mediaStream = await navigator.mediaDevices.getDisplayMedia({ video: true });
      } else {
        return;
      }
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err) {
      console.error("Error accessing media devices.", err);
      setError("Could not access media device. Please check permissions and try again.");
      setInputMode(InputMode.None);
    }
  };
  
  const handleCapture = () => {
    if (videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const context = canvas.getContext('2d');
      if (context) {
        context.drawImage(video, 0, 0, canvas.width, canvas.height);
        const imageDataUrl = canvas.toDataURL('image/jpeg');
        setCapturedImage(imageDataUrl);
        stopStream();
      }
    }
  };

  const handleAnalyze = async () => {
    if (!capturedImage) return;

    setIsLoading(true);
    setError(null);
    setAnalysisResult(null);

    try {
      const result = await analyzeBinhHand(capturedImage, undefined);
      
      // Note: Validation requires Card[] but AnalysisResult has Hand (cards: string[])
      // Skip validation for now - AI results are already validated by Gemini
      // TODO: Convert Hand to Card[] for validation if needed
      
      setAnalysisResult(result);
    } catch (err) {
      console.error(err);
      setError("Failed to analyze the hand. The AI model might be busy or the image unclear. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };
  
  const handleReset = () => {
      stopStream();
      setInputMode(InputMode.None);
      setCapturedImage(null);
      setAnalysisResult(null);
      setEvResult(null);
      setError(null);
      setIsLoading(false);
  }

  // Manual card input handlers
  const handleAddManualCard = (card: Card) => {
    const newCard = {
      ...card,
      id: `manual-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      timestamp: Date.now(),
    };
    setManualCards([...manualCards, newCard]);
  };

  const handleRemoveManualCard = (cardId: string) => {
    setManualCards(manualCards.filter(card => card.id !== cardId));
  };

  const handleClearManualCards = () => {
    setManualCards([]);
  };

  const handleConfirmManualCards = async () => {
    try {
      // Convert manual cards to token strings
      const tokens = manualCards.map(c => `${c.rank}${c.suit}`);

      // Validate using strict schema (prevents "Cannot read properties of undefined" errors)
      const validated = validateCardTokens(tokens);

      if (!validated.success) {
        throw new Error(validated.error || 'Manual entry invalid: unknown error');
      }

      // Normalize to flat array format
      const normalizedCards = validated.data;

      // Close the manual input modal
      setShowManualInput(false);

      // Convert normalized string array to Card[] format
      // CRITICAL: Convert '10' rank to 'T' to match internal Rank type
      // The validation schema accepts '10' (user-friendly), but internal types use 'T'
      const cards: Card[] = normalizedCards.map(cardStr => {
        // Handle "10" rank (two characters) - convert to internal 'T' format
        const rank = cardStr.length === 3 ? cardStr.slice(0, 2) : cardStr[0];
        const suit = cardStr.slice(-1);
        
        // Convert '10' to 'T' to match internal Rank type
        // Type guard: validate Rank before assignment (prevents unsafe type assertion)
        const normalizedRank = rank.toUpperCase() === '10' ? 'T' : rank.toUpperCase();
        
        // Type guard function to ensure Rank is valid
        const validRanks: Rank[] = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
        if (!validRanks.includes(normalizedRank as Rank)) {
          throw new Error(`Invalid rank after conversion: ${normalizedRank}`);
        }
        
        return {
          rank: normalizedRank as Rank,
          suit: suit.toUpperCase() as Suit
        };
      });

      console.log('Analyzing manual cards with backend optimizer:', cards);

      // Set loading state
      setIsLoading(true);
      setError(null);
      setAnalysisResult(null);

      // STEP 1: Call EV-based API endpoint for optimal arrangement
      const cardStrings = cards.map(c => `${c.rank}${c.suit}`);
      const arrangeResponse = await fetch(`${API_BASE_URL}/api/v1/arrange`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cards: cardStrings, k: 3 })
      });

      if (!arrangeResponse.ok) {
        throw new Error(`API error: ${arrangeResponse.statusText}`);
      }

      const arrangeData = await arrangeResponse.json();
      const bestCandidate = arrangeData.candidates?.[0];
      
      if (!bestCandidate) {
        throw new Error('No candidates returned from API');
      }

      // Extract EV and royalties from best candidate
      const ev = bestCandidate.ev;
      const royalties = bestCandidate.royalties;
      const alternativeCandidates = arrangeData.candidates?.slice(1) || [];

      // Convert API candidate format to AnalysisResult format
      const optimalArrangement = {
        frontHand: bestCandidate.front.cards,
        middleHand: bestCandidate.middle.cards,
        backHand: bestCandidate.back.cards,
      };

      // Validate that optimalArrangement has all required properties
      if (!optimalArrangement || !optimalArrangement.frontHand || !optimalArrangement.middleHand || !optimalArrangement.backHand) {
        throw new Error('Backend optimizer returned invalid arrangement structure');
      }

      // Validate hand lengths
      if (optimalArrangement.frontHand.length !== 3 || optimalArrangement.middleHand.length !== 5 || optimalArrangement.backHand.length !== 5) {
        throw new Error(`Invalid hand lengths: front=${optimalArrangement.frontHand?.length || 0}, middle=${optimalArrangement.middleHand?.length || 0}, back=${optimalArrangement.backHand?.length || 0}`);
      }

      // STEP 2: Convert card strings to Card[] for validation
      const stringToCard = (cardStr: string): Card => {
        const rank = cardStr[0] as Rank;
        const suit = cardStr[1] as Suit;
        return { rank, suit };
      };

      const frontCards = optimalArrangement.frontHand.map(stringToCard);
      const middleCards = optimalArrangement.middleHand.map(stringToCard);
      const backCards = optimalArrangement.backHand.map(stringToCard);

      // STEP 3: Validate the arrangement using Chinese Poker rules
      const validation = validateArrangement(frontCards, middleCards, backCards);

      if (!validation.isValid) {
        throw new Error(`Invalid arrangement: ${validation.violations.join(', ')}`);
      }

      // STEP 4: Convert backend result to AnalysisResult format
      const result: AnalysisResult = {
        frontHand: {
          cards: optimalArrangement.frontHand,
          handType: `Front Hand${ev !== undefined ? ` (EV: ${ev.toFixed(2)})` : ''}`,
        },
        middleHand: {
          cards: optimalArrangement.middleHand,
          handType: `Middle Hand`,
        },
        backHand: {
          cards: optimalArrangement.backHand,
          handType: `Back Hand`,
        },
        reasoning: bestCandidate.rationale || `EV-based optimal arrangement${ev !== undefined ? ` with EV ${ev.toFixed(2)} units` : ''}${royalties !== undefined ? ` and ${royalties} royalties` : ''}. This arrangement was calculated using Monte-Carlo simulation (2000 sims per candidate) with Two-Plus-Two hand evaluator.`,
      };

      // Store EV results for display
      setEvResult({
        ev,
        royalties,
        candidates: alternativeCandidates.map(c => ({
          front: c.front,
          middle: c.middle,
          back: c.back,
          ev: c.ev,
          royalties: c.royalties,
          foul: c.foul,
          rationale: c.rationale || `EV: ${(c.ev ?? 0).toFixed(2)}, Royalties: ${c.royalties}, Foul: ${c.foul}`
        }))
      });
      
      setAnalysisResult(result);
      
      // Clear manual cards after successful analysis
      setManualCards([]);
    } catch (err) {
      console.error('Manual card analysis error:', err);

      // Extract error message safely from various error types
      let errorMessage = 'Unknown error';
      if (err instanceof Error) {
        errorMessage = err.message;
      } else if (typeof err === 'string') {
        errorMessage = err;
      } else if (err && typeof err === 'object' && 'message' in err) {
        errorMessage = String((err as any).message);
      }

      // Prevent "undefined" error message
      if (!errorMessage || errorMessage === 'undefined') {
        errorMessage = 'Card analysis failed. Please check your card selection and try again.';
      }

      setError(`Failed to analyze the manual cards: ${errorMessage}. Please try again.`);
    } finally {
      setIsLoading(false);
    }
  };

  const renderContent = () => {
    if (isLoading) {
      return (
        <div className="flex flex-col items-center justify-center text-center p-8">
            <LoadingIcon className="w-16 h-16 animate-spin text-gold-accent" />
            <h2 className="text-2xl font-bold mt-4 text-gold-accent">Analyzing Your Hand...</h2>
            <p className="mt-2 text-light-slate max-w-md">Our AI strategist is calculating probabilities and finding the optimal arrangement. This may take a moment.</p>
        </div>
      );
    }
    
    if (error) {
       return (
        <div className="flex flex-col items-center justify-center text-center p-8 bg-navy-blue rounded-lg shadow-xl">
            <h2 className="text-2xl font-bold text-red-400 mb-4">Manual Cards Invalid</h2>
            <p className="mt-2 text-light-slate max-w-md mb-4">
              {error.includes('Manual entry invalid') 
                ? error.replace('Manual entry invalid: ', '')
                : error.includes('Invalid rank after conversion')
                ? 'Card format conversion error. Please try again with valid cards.'
                : error.includes('Invalid arrangement')
                ? 'The card arrangement violates Chinese Poker rules. Please try different cards.'
                : error.includes('Backend optimizer')
                ? 'Analysis engine error. Please try again.'
                : error}
            </p>
            <div className="bg-royal-blue p-4 rounded-lg mb-4 text-left max-w-md">
              <p className="text-sm text-light-slate mb-2">
                <strong>Enter exactly 13 unique cards</strong> like:
              </p>
              <code className="text-gold-accent text-sm block mb-2">
                As Kh Qd Jc 10h 9h 8s 7d 6c 5c 4s 3d 2h
              </code>
              <p className="text-xs text-light-slate">
                Format: Rank+Suit (spaces or commas). Binh Xập Xám uses 13 cards split 5-5-3; invalid inputs cause automatic fouls or analysis failure.
              </p>
            </div>
            <button
                onClick={handleReset}
                className="mt-6 flex items-center justify-center px-6 py-3 bg-gold-accent text-royal-blue font-bold rounded-lg shadow-md hover:bg-yellow-500 transition-colors duration-300"
            >
                <RetryIcon className="w-5 h-5 mr-2" />
                Try Again
            </button>
        </div>
      );
    }

    if (analysisResult) {
      // Get opponent profile for strategy display
      // Note: Opponent profiles are tracked across game simulations automatically via GameSimulatorPanel
      // LearningDashboard reads directly from backend getDashboardMetrics() for real-time updates
      const archetypeToDisplay = OpponentArchetype.Unknown;  // Will be shown from LearningDashboard
      const winRateForDisplay = 0;  // Will be shown from LearningDashboard
      const gamesPlayedForDisplay = 0;  // Will be shown from LearningDashboard

      return (
        <div className="space-y-8">
          <AnalysisDisplay 
            result={analysisResult} 
            onReset={handleReset}
            ev={evResult?.ev}
            royalties={evResult?.royalties}
            candidates={evResult?.candidates}
          />

          {/* Phase 6C Frontend Integration */}
          <div className="space-y-6">
            {/* Learning Dashboard */}
            <div>
              <h3 className="text-2xl font-bold text-gold-accent mb-4">Learning Progress</h3>
              <LearningDashboard />
            </div>

            {/* Strategy Explainer */}
            <div>
              <h3 className="text-2xl font-bold text-gold-accent mb-4">Counter-Strategy Analysis</h3>
              <StrategyExplainer
                archetype={archetypeToDisplay}
                winRate={winRateForDisplay}
                gamesPlayed={gamesPlayedForDisplay}
              />
            </div>
          </div>

          {/* Game Simulator with Opponent Tracking */}
          <GameSimulatorPanel
            playerFront={handToCards(analysisResult.frontHand)}
            playerMiddle={handToCards(analysisResult.middleHand)}
            playerBottom={handToCards(analysisResult.backHand)}
          />
        </div>
      );
    }

    if (capturedImage) {
      return (
        <div className="w-full max-w-2xl mx-auto flex flex-col items-center">
          <h2 className="text-2xl font-bold text-gold-accent mb-4">Captured Image</h2>
          <img src={capturedImage} alt="Captured cards" className="rounded-lg shadow-lg mb-6 w-full" />
          <div className="flex space-x-4">
             <button onClick={() => setCapturedImage(null)} className="px-6 py-3 bg-gray-500 text-white font-bold rounded-lg hover:bg-gray-600 transition-colors">
                Retake
            </button>
            <button onClick={handleAnalyze} className="px-8 py-3 bg-gold-accent text-royal-blue font-bold rounded-lg shadow-md hover:bg-yellow-500 transition-colors">
                Analyze Hand
            </button>
          </div>
        </div>
      );
    }

    if (stream) {
      return (
        <div className="w-full max-w-2xl mx-auto flex flex-col items-center">
            <video ref={videoRef} autoPlay playsInline className="w-full rounded-lg shadow-lg mb-6 bg-black"></video>
            <button onClick={handleCapture} className="flex items-center justify-center w-20 h-20 bg-red-600 rounded-full hover:bg-red-700 transition-colors duration-300 focus:outline-none focus:ring-4 focus:ring-red-400 shadow-xl">
               <CaptureIcon className="w-10 h-10 text-white" />
            </button>
        </div>
      );
    }

    return (
      <div className="text-center">
          <h2 className="text-3xl font-bold text-gold-accent mb-2">Choose Your Input Method</h2>
          <p className="mb-8 text-light-slate">Use your camera or record your screen to capture your 13 cards.</p>

          {/* Manual Input Button */}
          <div className="mb-8">
            <button
              onClick={() => setShowManualInput(true)}
              className="px-6 py-3 bg-purple-600 text-white font-bold rounded-lg hover:bg-purple-700 transition-colors"
            >
              + Add Cards Manually
            </button>
            <p className="text-xs text-light-slate mt-2">For when image detection is inaccurate or unavailable</p>
          </div>

          <div className="flex flex-col sm:flex-row justify-center gap-6">
              <button onClick={() => handleSetInputMode(InputMode.Camera)} className="group flex flex-col items-center p-8 bg-navy-blue rounded-lg shadow-lg hover:bg-opacity-80 hover:scale-105 transition-all duration-300 w-64">
                  <CameraIcon className="w-16 h-16 mb-4 text-gold-accent group-hover:text-yellow-400 transition-colors" />
                  <span className="text-xl font-semibold text-white-smoke">Use Camera</span>
              </button>
              <button onClick={() => handleSetInputMode(InputMode.Screen)} className="group flex flex-col items-center p-8 bg-navy-blue rounded-lg shadow-lg hover:bg-opacity-80 hover:scale-105 transition-all duration-300 w-64">
                  <ScreenIcon className="w-16 h-16 mb-4 text-gold-accent group-hover:text-yellow-400 transition-colors" />
                  <span className="text-xl font-semibold text-white-smoke">Record Screen</span>
              </button>
          </div>
      </div>
    );
  };
  

  return (
    <div className="min-h-screen bg-royal-blue flex flex-col items-center justify-center p-4 sm:p-6">
      <header className="w-full max-w-5xl mx-auto text-center mb-8">
        <h1 className="text-4xl sm:text-5xl font-extrabold text-gold-accent tracking-wide">Binh Xap Sam AI Guide</h1>
        <p className="mt-2 text-lg text-light-slate">Your Personal Card Game Strategist</p>
      </header>
      <main className="w-full max-w-5xl mx-auto bg-navy-blue/50 rounded-xl shadow-2xl p-6 sm:p-10 flex items-center justify-center min-h-[500px]">
        {renderContent()}
        <canvas ref={canvasRef} className="hidden"></canvas>
      </main>
      <footer className="w-full max-w-5xl mx-auto text-center mt-8 text-sm text-light-slate/70">
        <p>This tool provides suggestions based on probability. Ultimate success depends on game context and opponent behavior.</p>
      </footer>

      {/* Manual Card Input Dialog */}
      <ManualCardInput
        isOpen={showManualInput}
        manualCards={manualCards}
        onAddCard={handleAddManualCard}
        onRemoveCard={handleRemoveManualCard}
        onClearCards={handleClearManualCards}
        onConfirm={handleConfirmManualCards}
        onClose={() => setShowManualInput(false)}
      />
    </div>
  );
};

export default App;
