'use client';

import React, { useState } from 'react';
import type { OpenStoryManifest } from '@/lib/types';

interface PromptFormProps {
  onManifest: (manifest: OpenStoryManifest) => void;
}

export default function PromptForm({ onManifest }: PromptFormProps) {
  const [prompt, setPrompt] = useState('Barnaby Bunny on a cozy Halloween adventure');
  const [pages, setPages] = useState(8);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [progress, setProgress] = useState<string[]>([]);

  async function handleMakeStory(e: React.FormEvent) {
    e.preventDefault();

    if (!prompt.trim()) {
      setMessage('Please enter a story prompt');
      return;
    }

    setLoading(true);
    setMessage('');
    setProgress(['✨ Dreaming up your story...']);

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          pages,
          voice: 'CLOUD_TTS_JOURNEY',
          readingLevel: 'K'
        })
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({ error: 'Unknown error' }));
        throw new Error(errorData.error || `HTTP ${res.status}`);
      }

      setProgress(prev => [...prev, '🎨 Painting illustrations...']);

      const manifest: OpenStoryManifest = await res.json();

      setProgress(prev => [...prev, '🎙️ Recording narration...']);

      if (!manifest.slides || manifest.slides.length === 0) {
        throw new Error('No story pages were generated');
      }

      setProgress(prev => [...prev, '✅ Story complete!']);

      // Small delay for UX
      setTimeout(() => {
        onManifest(manifest);
      }, 500);

    } catch (error: any) {
      console.error('Story generation error:', error);
      setMessage(`❌ ${error?.message || 'Generation failed. Please try again.'}`);
      setProgress([]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="bg-white/90 backdrop-blur-sm p-8 rounded-3xl shadow-2xl border border-primary-100">
        <div className="mb-6">
          <h1 className="text-4xl font-serif font-bold text-primary-800 mb-2">
            AiCan Read
          </h1>
          <p className="text-slate-600">
            Create magical storybooks with AI-generated illustrations and narration
          </p>
        </div>

        <form onSubmit={handleMakeStory} className="space-y-6">
          {/* Prompt Input */}
          <div>
            <label htmlFor="prompt" className="block text-sm font-medium text-slate-700 mb-2">
              Story Prompt
            </label>
            <textarea
              id="prompt"
              value={prompt}
              onChange={e => setPrompt(e.target.value)}
              placeholder="Example: A brave bunny explores a magical forest..."
              className="w-full h-32 p-4 border-2 border-slate-200 rounded-xl focus:border-primary-500 focus:ring-2 focus:ring-primary-200 transition-all resize-none"
              disabled={loading}
            />
          </div>

          {/* Pages Slider */}
          <div>
            <label htmlFor="pages" className="block text-sm font-medium text-slate-700 mb-2">
              Number of Pages: {pages}
            </label>
            <input
              id="pages"
              type="range"
              min="6"
              max="12"
              value={pages}
              onChange={e => setPages(Number(e.target.value))}
              className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-primary-600"
              disabled={loading}
            />
            <div className="flex justify-between text-xs text-slate-500 mt-1">
              <span>6 pages</span>
              <span>12 pages</span>
            </div>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading || !prompt.trim()}
            className="w-full px-6 py-4 rounded-xl font-semibold text-white bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 disabled:from-slate-300 disabled:to-slate-400 disabled:cursor-not-allowed shadow-lg hover:shadow-xl transition-all duration-200 transform hover:scale-[1.02] active:scale-[0.98]"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                    fill="none"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                  />
                </svg>
                Creating your story...
              </span>
            ) : (
              'Create My Story'
            )}
          </button>

          {/* Progress Messages */}
          {progress.length > 0 && (
            <div className="space-y-2 p-4 bg-primary-50 rounded-xl">
              {progress.map((msg, i) => (
                <div
                  key={i}
                  className="text-sm text-primary-700 animate-fade-in"
                  style={{ animationDelay: `${i * 100}ms` }}
                >
                  {msg}
                </div>
              ))}
            </div>
          )}

          {/* Error Message */}
          {message && !loading && (
            <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl">
              <p className="text-sm text-rose-700">{message}</p>
            </div>
          )}
        </form>

        <div className="mt-6 pt-6 border-t border-slate-200">
          <p className="text-xs text-slate-500 text-center">
            Powered by Google Gemini AI • Images by Imagen 3 • Narration by Gemini TTS
          </p>
        </div>
      </div>
    </div>
  );
}
