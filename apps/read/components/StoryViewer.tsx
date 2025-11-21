'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import type { OpenStoryManifest } from '@/lib/types';
import FeedbackPanel from '@/components/FeedbackPanel';

interface StoryViewerProps {
  manifest: OpenStoryManifest;
  onRestart: () => void;
}

export default function StoryViewer({ manifest, onRestart }: StoryViewerProps) {
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const slide = useMemo(() => manifest.slides[idx], [manifest, idx]);
  const isLastPage = idx === manifest.slides.length - 1;
  const isFirstPage = idx === 0;

  // Handle audio playback
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    audio.pause();
    audio.currentTime = 0;

    if (playing && slide?.audio) {
      audio.play().catch(err => {
        console.error('Audio playback failed:', err);
        setPlaying(false);
      });
    }
  }, [idx, slide?.audio, playing]);

  // Auto-advance on audio end
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const onEnded = () => {
      if (idx < manifest.slides.length - 1) {
        setIdx(i => i + 1);
      } else {
        setPlaying(false);
      }
    };

    audio.addEventListener('ended', onEnded);
    return () => audio.removeEventListener('ended', onEnded);
  }, [idx, manifest.slides.length]);

  // Timer fallback if no audio
  useEffect(() => {
    if (!playing || slide?.audio) return;

    const duration = slide?.durationSec && slide.durationSec > 0
      ? slide.durationSec * 1000
      : 3500;

    const timer = setTimeout(() => {
      if (idx < manifest.slides.length - 1) {
        setIdx(i => i + 1);
      } else {
        setPlaying(false);
      }
    }, duration);

    return () => clearTimeout(timer);
  }, [playing, slide?.audio, slide?.durationSec, idx, manifest.slides.length]);

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' && !isLastPage) {
        setIdx(i => i + 1);
      } else if (e.key === 'ArrowLeft' && !isFirstPage) {
        setIdx(i => i - 1);
      } else if (e.key === ' ') {
        e.preventDefault();
        setPlaying(p => !p);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isLastPage, isFirstPage]);

  return (
    <div className="w-full max-w-6xl mx-auto space-y-6">
      {/* Story Title */}
      <div className="text-center">
        <h1 className="text-4xl font-serif font-bold text-primary-800 mb-2">
          {manifest.title}
        </h1>
        {manifest.author && (
          <p className="text-slate-600">by {manifest.author}</p>
        )}
      </div>

      {/* Story Card */}
      <div className="bg-white rounded-2xl overflow-hidden shadow-2xl">
        <div className="grid md:grid-cols-2 gap-0">
          {/* Image Panel */}
          <div className="aspect-[4/3] bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center relative overflow-hidden">
            {slide?.image ? (
              <img
                src={slide.image}
                alt={slide.text.slice(0, 60)}
                className="w-full h-full object-cover"
                loading="lazy"
              />
            ) : (
              <div className="text-slate-400 text-center p-8">
                <svg
                  className="w-16 h-16 mx-auto mb-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
                  />
                </svg>
                <p>Loading illustration...</p>
              </div>
            )}

            {/* Page Number Indicator */}
            <div className="absolute top-4 right-4 bg-white/90 backdrop-blur-sm px-3 py-1 rounded-full text-sm font-semibold text-primary-700">
              {idx + 1} / {manifest.slides.length}
            </div>
          </div>

          {/* Text Panel */}
          <div className="p-8 md:p-12 flex flex-col justify-center">
            <p className="text-2xl font-serif leading-relaxed text-slate-800">
              {slide?.text}
            </p>

            {/* Playing Indicator */}
            {playing && (
              <div className="mt-6 flex items-center gap-2 text-primary-600">
                <div className="flex gap-1">
                  <div className="w-1 h-4 bg-current animate-pulse" style={{ animationDelay: '0ms' }} />
                  <div className="w-1 h-4 bg-current animate-pulse" style={{ animationDelay: '150ms' }} />
                  <div className="w-1 h-4 bg-current animate-pulse" style={{ animationDelay: '300ms' }} />
                </div>
                <span className="text-sm">Playing...</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
        <div className="flex flex-wrap items-center justify-center gap-3">
          {/* Play/Pause */}
          <button
            onClick={() => setPlaying(p => !p)}
            className="px-6 py-3 rounded-xl font-semibold text-white bg-primary-600 hover:bg-primary-700 shadow-md hover:shadow-lg transition-all transform hover:scale-105 active:scale-95 flex items-center gap-2"
          >
            {playing ? (
              <>
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z" />
                </svg>
                Pause
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M8 5v14l11-7z" />
                </svg>
                Play
              </>
            )}
          </button>

          {/* Previous */}
          <button
            onClick={() => setIdx(i => Math.max(0, i - 1))}
            disabled={isFirstPage}
            className="px-4 py-3 rounded-xl font-medium bg-slate-200 hover:bg-slate-300 disabled:bg-slate-100 disabled:text-slate-400 disabled:cursor-not-allowed transition-all"
          >
            ← Previous
          </button>

          {/* Next */}
          <button
            onClick={() => setIdx(i => Math.min(manifest.slides.length - 1, i + 1))}
            disabled={isLastPage}
            className="px-4 py-3 rounded-xl font-medium bg-slate-200 hover:bg-slate-300 disabled:bg-slate-100 disabled:text-slate-400 disabled:cursor-not-allowed transition-all"
          >
            Next →
          </button>

          {/* Restart */}
          <button
            onClick={onRestart}
            className="px-4 py-3 rounded-xl font-medium bg-rose-500 hover:bg-rose-600 text-white transition-all ml-auto"
          >
            New Story
          </button>
        </div>

        {/* Progress Bar */}
        <div className="mt-4">
          <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary-600 transition-all duration-300"
              style={{ width: `${((idx + 1) / manifest.slides.length) * 100}%` }}
            />
          </div>
        </div>

        {/* Keyboard Hints */}
        <div className="mt-4 text-center text-xs text-slate-500">
          Use arrow keys to navigate • Space to play/pause
        </div>
      </div>

      {/* Hidden Audio Element */}
      <audio
        ref={audioRef}
        src={slide?.audio}
        preload="auto"
        playsInline
        className="hidden"
      />

      {/* Feedback */}
      {manifest.id && (
        <FeedbackPanel
          storyId={manifest.id}
          prompt={manifest.metadata?.prompt}
          readingLevel={manifest.metadata?.readingLevel}
          pagesRequested={manifest.metadata?.pagesRequested}
        />
      )}
    </div>
  );
}
