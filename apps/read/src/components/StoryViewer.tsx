import React, { useMemo, useEffect, useState, useRef } from "react";
import { useStoryStore } from '../store/useStoryStore';
import { AudioPlayer } from '../utils/audioPlayer';

export const StoryViewer: React.FC = () => {
  const {
    storyPages, currentPage, animationClass, isAnimating, isStoryPlaying, playbackRate, setPlaybackRate,
    isBgmMuted, isDownloading, isCodeModalOpen, copyButtonText,
    storyTitle, handlePageTurn, toggleStoryPlayback, toggleBgm,
    handleDownload, resetState, setIsCodeModalOpen, setIsAppCodeModalOpen, handleCopyCode,
    playNarrationForCurrentPage, setupAndPlayBgm, backgroundAudioData,
    manifest
  } = useStoryStore();
  
  // Audio player state for manifest-based playback
  const [isPlaying, setIsPlaying] = useState(false);
  const [autoAdvance, setAutoAdvance] = useState(true);
  const [isDarkMode, setIsDarkMode] = useState(() => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('aican-dark-mode') === 'true';
    }
    return false;
  });
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // NEW: AudioPlayer instance for base64 audio data
  const audioPlayerRef = useRef<AudioPlayer>(new AudioPlayer());

  const goToPrevPage = () => handlePageTurn('prev');
  const goToNextPage = () => handlePageTurn('next');
  const totalPages = useManifest ? slides.length : storyPages.length;
  const progressPercent = totalPages > 0 ? (currentPage / (totalPages - 1)) * 100 : 0;

  const goToPage = (pageNum: number) => {
    const targetPage = Math.max(0, Math.min(pageNum, totalPages - 1));
    if (targetPage !== currentPage) {
      for (let i = 0; i < Math.abs(targetPage - currentPage); i++) {
        if (targetPage > currentPage) handlePageTurn('next');
        else handlePageTurn('prev');
      }
    }
  };
  
  const storyDataJson = useMemo(() => JSON.stringify({
    title: storyTitle,
    pages: storyPages.map(p => ({
        text: p.text,
        imageUrl: p.imageUrl,
        audioData: p.audioData ? '...base64_data...' : null
    }))
  }, null, 2), [storyTitle, storyPages]);
  
  useEffect(() => {
    if (isStoryPlaying && !isAnimating) {
      // Small delay to allow page turn animation to settle
      const timeoutId = setTimeout(playNarrationForCurrentPage, 100);
      return () => clearTimeout(timeoutId);
    }
  }, [currentPage, isStoryPlaying, isAnimating, playNarrationForCurrentPage]);

  useEffect(() => {
    if (backgroundAudioData) {
      setupAndPlayBgm();
    }
  }, [backgroundAudioData, setupAndPlayBgm]);
  
  // NEW: Support both manifest.slides and storyPages
  const slides = manifest?.slides || [];
  const useManifest = slides.length > 0;
  const currentSlide = useManifest ? slides[currentPage] : null;
  const currentPageData = useManifest ? {
    text: currentSlide?.caption || '',
    imageUrl: currentSlide?.image || null,
    audioData: currentSlide?.audio || null
  } : storyPages?.[currentPage];
  const hasAudio = storyPages?.every(p => p?.audioData) || false;
  const hasBgm = !!backgroundAudioData;
  
  // Audio playback control (manifest mode with audio elements)
  useEffect(() => {
    const a = audioRef.current;
    if (!a || !useManifest) return;
    a.volume = 1;
    if (isPlaying) a.play().catch(() => setIsPlaying(false));
    else a.pause();
  }, [isPlaying, currentPage, useManifest]);

  // Auto-advance on audio end (manifest mode)
  useEffect(() => {
    const a = audioRef.current;
    if (!a || !useManifest) return;
    const onEnded = () => {
      if (autoAdvance && currentPage < slides.length - 1) {
        goToNextPage();
      } else {
        setIsPlaying(false);
      }
    };
    a.addEventListener('ended', onEnded);
    return () => a.removeEventListener('ended', onEnded);
  }, [autoAdvance, currentPage, slides.length, useManifest]);

  // NEW: Audio playback for base64 storybook audio (non-manifest mode)
  useEffect(() => {
    if (useManifest || !isStoryPlaying || !currentPageData?.audioData) return;

    const player = audioPlayerRef.current;

    player.play(currentPageData.audioData).catch(error => {
      console.error('Failed to play audio:', error);
      // Fall back to automatic page advance
      if (autoAdvance && currentPage < storyPages.length - 1) {
        setTimeout(() => goToNextPage(), 3000);
      }
    });

    // Register auto-advance callback
    player.onEnded(() => {
      if (autoAdvance && currentPage < storyPages.length - 1) {
        goToNextPage();
      }
    });

    return () => {
      player.stop();
    };
  }, [currentPage, isStoryPlaying, currentPageData?.audioData, useManifest, autoAdvance, storyPages.length]);
  
  // NEW: Fallback timer for slides without audio (manifest mode)
  useEffect(() => {
    if (!useManifest || !currentSlide || currentSlide.audio || !autoAdvance || !isPlaying) return;
    const ms = (currentSlide.durationSec && currentSlide.durationSec > 0) ? currentSlide.durationSec * 1000 : 3500;
    const timer = setTimeout(() => {
      if (currentPage < slides.length - 1) goToNextPage();
      else setIsPlaying(false);
    }, ms);
    return () => clearTimeout(timer);
  }, [currentSlide, currentPage, autoAdvance, isPlaying, slides.length, useManifest]);

  // H2: Keyboard Shortcuts Handler
  useEffect(() => {
    const handleKeyPress = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;

      switch(e.code) {
        case 'ArrowRight':
          e.preventDefault();
          if (currentPage < totalPages - 1) goToNextPage();
          break;
        case 'ArrowLeft':
          e.preventDefault();
          if (currentPage > 0) goToPrevPage();
          break;
        case 'Space':
          e.preventDefault();
          useManifest ? setIsPlaying(!isPlaying) : toggleStoryPlayback();
          break;
        case 'KeyA':
          e.preventDefault();
          setAutoAdvance(!autoAdvance);
          break;
        case 'KeyH':
          e.preventDefault();
          alert('Keyboard Shortcuts:\n→ Next page\n← Previous page\nSpace Play/Pause\nA Toggle auto-advance\nD Dark mode\nH This help');
          break;
        case 'KeyD':
          e.preventDefault();
          setIsDarkMode(!isDarkMode);
          break;
        default:
          break;
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [currentPage, totalPages, isPlaying, autoAdvance, isDarkMode, useManifest, toggleStoryPlayback]);

  // H5: Persist dark mode to localStorage
  useEffect(() => {
    localStorage.setItem('aican-dark-mode', isDarkMode.toString());
  }, [isDarkMode]);

  if (!currentPageData) {
    return null; 
  }

  return (
    <div className="storybook-container story-view book-enter" style={{
      backgroundColor: isDarkMode ? '#1a1a1a' : '#fff',
      color: isDarkMode ? '#e0e0e0' : '#333',
      transition: 'background-color 0.3s, color 0.3s'
    }}>
      <div className={`book-wrapper ${animationClass}`}>
        <div className="book">
          <div className="page left-page" onClick={goToPrevPage} role="button" aria-label="Go to previous page">
            {currentPageData.imageUrl ?
              <img src={currentPageData.imageUrl} alt={`Illustration for page ${currentPage + 1}`} className="page-image" /> :
              <div className="image-placeholder">{currentPageData.error ? '⚠️' : 'Painting...'}</div>
            }
          </div>
          <div className="book-spine"></div>
          <div className="page right-page" onClick={goToNextPage} role="button" aria-label="Go to next page">
            <p className="page-text">{currentPageData.text}</p>
            {currentPageData.error && <p className="page-error">Could not generate all assets for this page.</p>}
          </div>
        </div>
      </div>
      {currentPage > 0 && <button onClick={goToPrevPage} className="nav-btn prev-btn" aria-label="Previous Page" disabled={isAnimating}>&#10094;</button>}
      {currentPage < (useManifest ? slides.length : storyPages.length) - 1 && <button onClick={goToNextPage} className="nav-btn next-btn" aria-label="Next Page" disabled={isAnimating}>&#10095;</button>}
      
      {/* Hidden audio element for manifest playback */}
      {useManifest && currentSlide?.audio && (
        <audio
          ref={audioRef}
          src={currentSlide.audio}
          preload="auto"
          playsInline
        />
      )}

      {/* Progress Bar with Chapter Navigation (H1 Feature) */}
      <div style={{margin: '15px 0'}}>
        <div style={{
          width: '100%',
          height: '8px',
          backgroundColor: '#e0e0e0',
          borderRadius: '4px',
          overflow: 'hidden',
          cursor: 'pointer',
          position: 'relative'
        }} onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const clickPercent = (e.clientX - rect.left) / rect.width;
          const targetPage = Math.round(clickPercent * (totalPages - 1));
          goToPage(targetPage);
        }}>
          <div style={{
            width: `${progressPercent}%`,
            height: '100%',
            backgroundColor: '#4CAF50',
            transition: 'width 0.3s ease',
            borderRadius: '4px'
          }} />
          <div style={{
            position: 'absolute',
            left: `${progressPercent}%`,
            top: '50%',
            transform: 'translateY(-50%)',
            width: '16px',
            height: '16px',
            backgroundColor: '#4CAF50',
            borderRadius: '50%',
            boxShadow: '0 2px 4px rgba(0,0,0,0.2)',
            marginLeft: '-8px'
          }} />
        </div>
        <div style={{fontSize: '0.9rem', color: '#666', textAlign: 'center', marginTop: '8px'}}>
          Chapter {currentPage + 1} of {totalPages} • Click progress bar to jump chapters
        </div>
      </div>

      {/* Keyboard shortcuts help */}
      <div style={{fontSize: '0.8rem', color: '#666', marginTop: '10px', textAlign: 'center'}}>
        Keyboard: Space (play/pause) | ← → (prev/next) | A (auto-advance) | H (help) | D (dark mode)
      </div>
      
      <div className="controls">
        <p className="page-indicator">Page {currentPage + 1} of {useManifest ? slides.length : storyPages.length}</p>
        {(hasAudio || (useManifest && currentSlide?.audio)) ? (
          <div className="audio-controls">
            {hasBgm && (
              <button onClick={toggleBgm} className="btn-tertiary" aria-label={isBgmMuted ? "Unmute BGM" : "Mute BGM"} title={isBgmMuted ? "Unmute BGM" : "Mute BGM"}>
                {isBgmMuted ? <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><line x1="23" y1="9" x2="17" y2="15"></line><line x1="17" y1="9" x2="23" y2="15"></line></svg> : <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path></svg>}
              </button>
            )}
            <button
              onClick={useManifest ? () => setIsPlaying(p => !p) : toggleStoryPlayback}
              aria-label={useManifest ? (isPlaying ? "Pause" : "Play") : (isStoryPlaying ? "Pause story" : "Play story")}
              className="play-pause-btn"
              title="Space: Play/Pause"
            >
              {useManifest ? (isPlaying ? '❚❚' : '▶') : (isStoryPlaying ? '❚❚' : '▶')}
            </button>
            {/* NEW: Volume control */}
            <input
              type="range"
              min="0"
              max="1"
              step="0.1"
              defaultValue="1"
              onChange={(e) => audioPlayerRef.current?.setVolume(parseFloat(e.target.value))}
              style={{width: '60px', cursor: 'pointer'}}
              title="Volume"
              aria-label="Volume control"
            />
            {/* NEW: Auto-advance toggle */}
            <button
              onClick={() => setAutoAdvance(!autoAdvance)}
              className={autoAdvance ? 'btn btn-tertiary' : 'btn btn-tertiary' }
              title="A: Toggle auto-advance pages"
              style={{opacity: autoAdvance ? 1 : 0.5}}
            >
              🔄 {autoAdvance ? 'Auto' : 'Manual'}
            </button>
            {!useManifest && (
              <div className="playback-speed-control">
                <label htmlFor="speed-select">Speed:</label>
                <select id="speed-select" value={playbackRate} onChange={(e) => setPlaybackRate(parseFloat(e.target.value))} aria-label="Playback speed">
                  <option value="0.75">0.75x</option><option value="1">Normal</option><option value="1.25">1.25x</option><option value="1.5">1.5x</option>
                </select>
              </div>
            )}
          </div>
        ) : <div />}
        <div className="action-buttons">
          <button
            onClick={() => setIsDarkMode(!isDarkMode)}
            className="btn btn-tertiary"
            title="Toggle dark mode (D)"
            style={{opacity: isDarkMode ? 0.9 : 0.6}}
          >
            {isDarkMode ? '☀️' : '🌙'}
          </button>
          <button onClick={() => setIsCodeModalOpen(true)} className="btn btn-tertiary" title="Get story code"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M15 21a1 1 0 0 1-1-1v-4a1 1 0 1 1 2 0v4a1 1 0 0 1-1 1zm-6 0a1 1 0 0 1-1-1v-4a1 1 0 1 1 2 0v4a1 1 0 0 1-1 1z" /><path d="M10 13a1 1 0 0 1-1.414.086l-4-4a1 1 0 1 1 1.414-1.414l4 4A1 1 0 0 1 10 13zm5 0a1 1 0 0 1-.707.293A1 1 0 0 1 14 13.207l4-4a1 1 0 1 1 1.414 1.414l-4 4a1 1 0 0 1-.707.293z" /></svg></button>
          <button onClick={() => setIsAppCodeModalOpen(true)} className="btn btn-tertiary" title="Get app code"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg></button>
          <button onClick={handleDownload} className="btn btn-tertiary" disabled={isDownloading} title="Download story as PDF">{isDownloading ? <div className="mini-loader"></div> : <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" /></svg>}</button>
          <button onClick={resetState} className="btn btn-secondary">Start Over</button>
        </div>
      </div>
      {isCodeModalOpen && (
        <div className="modal-overlay" onClick={() => setIsCodeModalOpen(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header"><h2>Export Story Code</h2><button onClick={() => setIsCodeModalOpen(false)} className="close-modal-btn">&times;</button></div>
            <div className="modal-body"><p>You can use this JSON data to recreate your story's assets.</p><pre><code>{storyDataJson}</code></pre></div>
            <div className="modal-footer"><button onClick={handleCopyCode} className="btn btn-secondary">{copyButtonText}</button></div>
          </div>
        </div>
      )}
    </div>
  );
};
