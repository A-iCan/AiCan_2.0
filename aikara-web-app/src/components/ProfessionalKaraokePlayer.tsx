'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import WaveSurfer from 'wavesurfer.js'
import SpectrogramPlugin from 'wavesurfer.js/dist/plugins/spectrogram'
import TimelinePlugin from 'wavesurfer.js/dist/plugins/timeline'
import RegionsPlugin from 'wavesurfer.js/dist/plugins/regions'

interface TimingMarker {
  time: number
  marker_type: 'onset' | 'phoneme' | 'breath' | 'phrase_end'
  confidence: number
  phoneme?: string
  energy?: number
}

interface SyllableTiming {
  text: string
  start: number
  duration: number
}

interface WordTiming {
  text: string
  start: number
  duration: number
  syllables: SyllableTiming[]
}

interface LyricLine {
  text: string
  start: number
  duration: number
  words: WordTiming[]
  confidence: number
  highlight_modes: {
    line: boolean
    word: boolean
    syllable: boolean
    karaoke: boolean
  }
}

interface ProfessionalKaraokePlayerProps {
  audioUrl: string
  videoUrl?: string
  lyrics: LyricLine[]
  timingMarkers: TimingMarker[]
  metadata: {
    title: string
    artist?: string
    duration: number
    tempo?: number
    key?: string
  }
  qualityMetrics?: {
    snr_db: number
    sdr_db: number
    frequency_correlation: number
    vocal_suppression_db: number
  }
}

type HighlightMode = 'line' | 'word' | 'syllable' | 'karaoke'

export default function ProfessionalKaraokePlayer({
  audioUrl,
  videoUrl,
  lyrics,
  timingMarkers,
  metadata,
  qualityMetrics
}: ProfessionalKaraokePlayerProps) {
  const waveformRef = useRef<HTMLDivElement>(null)
  const spectrogramRef = useRef<HTMLDivElement>(null)
  const wavesurfer = useRef<WaveSurfer | null>(null)
  const videoRef = useRef<HTMLVideoElement>(null)
  const animationRef = useRef<number>()
  const lyricsContainerRef = useRef<HTMLDivElement>(null)
  
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [highlightMode, setHighlightMode] = useState<HighlightMode>('karaoke')
  const [showSpectrogram, setShowSpectrogram] = useState(false)
  const [microphoneEnabled, setMicrophoneEnabled] = useState(false)
  const [pitchShift, setPitchShift] = useState(0)
  const [tempo, setTempo] = useState(1.0)
  
  // Current lyric state
  const [currentLineIndex, setCurrentLineIndex] = useState(-1)
  const [currentWordIndex, setCurrentWordIndex] = useState(-1)
  const [currentSyllableIndex, setCurrentSyllableIndex] = useState(-1)

  // Initialize WaveSurfer with professional features
  useEffect(() => {
    if (!waveformRef.current) return

    wavesurfer.current = WaveSurfer.create({
      container: waveformRef.current,
      waveColor: '#8b5cf6',
      progressColor: '#d946ef',
      cursorColor: '#ec4899',
      barWidth: 2,
      barRadius: 2,
      cursorWidth: 2,
      height: 120,
      barGap: 1,
      normalize: true,
      backend: 'WebAudio',
      minPxPerSec: 100,
      // scrollParent: true, // Removed - not a valid option
      autoplay: false,
      interact: true,
      dragToSeek: true,
      hideScrollbar: false,
    })

    // Add timeline plugin
    wavesurfer.current.registerPlugin(
      TimelinePlugin.create({
        height: 20,
        insertPosition: 'beforebegin',
        timeInterval: 0.5,
        primaryLabelInterval: 5,
        secondaryLabelInterval: 1,
        style: {
          fontSize: '10px',
          color: '#6b7280',
        },
      })
    )

    // Add regions plugin for timing markers
    const regionsPlugin = RegionsPlugin.create()
    wavesurfer.current.registerPlugin(regionsPlugin)

    // Add spectrogram if enabled
    if (showSpectrogram && spectrogramRef.current) {
      wavesurfer.current.registerPlugin(
        SpectrogramPlugin.create({
          container: spectrogramRef.current,
          labels: true,
          height: 200,
          // splitChannels: false, // Not needed
        })
      )
    }

    wavesurfer.current.load(audioUrl)

    wavesurfer.current.on('ready', () => {
      setDuration(wavesurfer.current!.getDuration())
      
      // Add timing markers as regions
      timingMarkers.forEach((marker) => {
        const color = {
          onset: 'rgba(139, 92, 246, 0.3)',
          phoneme: 'rgba(217, 70, 239, 0.2)',
          breath: 'rgba(236, 72, 153, 0.2)',
          phrase_end: 'rgba(59, 130, 246, 0.3)',
        }[marker.marker_type]
        
        // Add region for timing marker
        regionsPlugin.addRegion({
          start: marker.time,
          end: marker.time + 0.05,
          color: color,
          drag: false,
          resize: false,
          id: `marker-${marker.time}-${marker.marker_type}`,
        })
      })
    })

    wavesurfer.current.on('play', () => setIsPlaying(true))
    wavesurfer.current.on('pause', () => setIsPlaying(false))
    wavesurfer.current.on('seeking', (progress) => {
      const time = progress * wavesurfer.current!.getDuration()
      setCurrentTime(time)
      if (videoRef.current) {
        videoRef.current.currentTime = time
      }
    })

    return () => {
      cancelAnimationFrame(animationRef.current!)
      wavesurfer.current?.destroy()
    }
  }, [audioUrl, showSpectrogram, timingMarkers])

  // Frame-perfect time update using requestAnimationFrame
  useEffect(() => {
    const updateTime = () => {
      if (wavesurfer.current && isPlaying) {
        const time = wavesurfer.current.getCurrentTime()
        setCurrentTime(time)
        
        // Update lyric indices
        updateLyricIndices(time)
        
        // Sync video if present
        if (videoRef.current && Math.abs(videoRef.current.currentTime - time) > 0.1) {
          videoRef.current.currentTime = time
        }
      }
      
      animationRef.current = requestAnimationFrame(updateTime)
    }
    
    if (isPlaying) {
      animationRef.current = requestAnimationFrame(updateTime)
    } else {
      cancelAnimationFrame(animationRef.current!)
    }
    
    return () => cancelAnimationFrame(animationRef.current!)
  }, [isPlaying])

  const updateLyricIndices = useCallback((time: number) => {
    // Find current line
    const lineIndex = lyrics.findIndex((line, index) => {
      const nextLine = lyrics[index + 1]
      return time >= line.start && (!nextLine || time < nextLine.start)
    })
    setCurrentLineIndex(lineIndex)
    
    if (lineIndex >= 0) {
      const line = lyrics[lineIndex]
      const lineTime = time - line.start
      
      // Find current word
      const wordIndex = line.words.findIndex((word, index) => {
        const nextWord = line.words[index + 1]
        return lineTime >= word.start && (!nextWord || lineTime < nextWord.start)
      })
      setCurrentWordIndex(wordIndex)
      
      if (wordIndex >= 0) {
        const word = line.words[wordIndex]
        const wordTime = lineTime - word.start
        
        // Find current syllable
        const syllableIndex = word.syllables.findIndex((syllable, index) => {
          const nextSyllable = word.syllables[index + 1]
          return wordTime >= syllable.start && (!nextSyllable || wordTime < nextSyllable.start)
        })
        setCurrentSyllableIndex(syllableIndex)
      }
      
      // Auto-scroll to current line
      if (lyricsContainerRef.current && lineIndex >= 0) {
        const lineElement = lyricsContainerRef.current.children[lineIndex] as HTMLElement
        if (lineElement) {
          lineElement.scrollIntoView({
            behavior: 'smooth',
            block: 'center'
          })
        }
      }
    }
  }, [lyrics])

  const getHighlightProgress = useCallback((
    line: LyricLine,
    lineIndex: number,
    wordIndex: number,
    syllableIndex: number
  ): { lineProgress: number; wordProgress: number; syllableProgress: number } => {
    if (lineIndex !== currentLineIndex) {
      return { lineProgress: 0, wordProgress: 0, syllableProgress: 0 }
    }
    
    const lineTime = currentTime - line.start
    const lineProgress = Math.min(Math.max(lineTime / line.duration, 0), 1)
    
    let wordProgress = 0
    let syllableProgress = 0
    
    if (wordIndex >= 0 && wordIndex < line.words.length) {
      const word = line.words[wordIndex]
      if (wordIndex === currentWordIndex) {
        const wordTime = lineTime - word.start
        wordProgress = Math.min(Math.max(wordTime / word.duration, 0), 1)
        
        if (syllableIndex >= 0 && syllableIndex < word.syllables.length) {
          const syllable = word.syllables[syllableIndex]
          if (syllableIndex === currentSyllableIndex) {
            const syllableTime = wordTime - syllable.start
            syllableProgress = Math.min(Math.max(syllableTime / syllable.duration, 0), 1)
          }
        }
      }
    }
    
    return { lineProgress, wordProgress, syllableProgress }
  }, [currentTime, currentLineIndex, currentWordIndex, currentSyllableIndex])

  const renderLyricLine = (line: LyricLine, lineIndex: number) => {
    const isCurrentLine = lineIndex === currentLineIndex
    const isPastLine = lineIndex < currentLineIndex
    const { lineProgress } = getHighlightProgress(line, lineIndex, 0, 0)
    
    return (
      <motion.div
        key={lineIndex}
        className={`mb-6 text-center transition-all duration-300 ${
          isCurrentLine ? 'scale-110' : isPastLine ? 'scale-95 opacity-50' : 'scale-100'
        }`}
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: lineIndex * 0.05 }}
      >
        {highlightMode === 'line' ? (
          // Line mode - highlight entire line
          <p className={`text-2xl font-bold ${
            isCurrentLine ? 'text-white' : isPastLine ? 'text-gray-500' : 'text-gray-400'
          }`}>
            {line.text}
          </p>
        ) : highlightMode === 'word' ? (
          // Word mode - highlight word by word
          <p className="text-2xl font-bold">
            {line.words.map((word, wordIndex) => {
              const isCurrentWord = isCurrentLine && wordIndex === currentWordIndex
              const isPastWord = isCurrentLine && wordIndex < currentWordIndex
              
              return (
                <span
                  key={wordIndex}
                  className={`transition-colors duration-200 ${
                    isCurrentWord ? 'text-white drop-shadow-glow' :
                    isPastWord || isPastLine ? 'text-gray-500' : 'text-gray-400'
                  }`}
                >
                  {word.text}{' '}
                </span>
              )
            })}
          </p>
        ) : highlightMode === 'syllable' ? (
          // Syllable mode - highlight syllable by syllable
          <p className="text-2xl font-bold">
            {line.words.map((word, wordIndex) => {
              const isCurrentWord = isCurrentLine && wordIndex <= currentWordIndex
              
              return (
                <span key={wordIndex}>
                  {word.syllables.map((syllable, syllableIndex) => {
                    const isCurrentSyllable = isCurrentLine && 
                      wordIndex === currentWordIndex && 
                      syllableIndex === currentSyllableIndex
                    const isPastSyllable = (isCurrentLine && wordIndex < currentWordIndex) ||
                      (isCurrentLine && wordIndex === currentWordIndex && syllableIndex < currentSyllableIndex)
                    
                    return (
                      <span
                        key={`${wordIndex}-${syllableIndex}`}
                        className={`transition-colors duration-100 ${
                          isCurrentSyllable ? 'text-white drop-shadow-glow' :
                          isPastSyllable || isPastLine ? 'text-gray-500' : 'text-gray-400'
                        }`}
                      >
                        {syllable.text}
                      </span>
                    )
                  })}
                  {' '}
                </span>
              )
            })}
          </p>
        ) : (
          // Karaoke mode - progressive fill
          <div className="relative inline-block">
            <p className="text-2xl font-bold text-gray-400">
              {line.text}
            </p>
            {isCurrentLine && (
              <div
                className="absolute inset-0 overflow-hidden"
                style={{ width: `${lineProgress * 100}%` }}
              >
                <p className="text-2xl font-bold text-white drop-shadow-glow whitespace-nowrap">
                  {line.text}
                </p>
              </div>
            )}
          </div>
        )}
        
        {/* Confidence indicator */}
        {line.confidence < 0.8 && (
          <span className="text-xs text-yellow-500 ml-2">
            ⚠️ {Math.round(line.confidence * 100)}% confidence
          </span>
        )}
      </motion.div>
    )
  }

  const togglePlayPause = () => {
    wavesurfer.current?.playPause()
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause()
      } else {
        videoRef.current.play()
      }
    }
  }

  const handleTempoChange = (newTempo: number) => {
    setTempo(newTempo)
    if (wavesurfer.current) {
      wavesurfer.current.setPlaybackRate(newTempo)
    }
  }

  const handlePitchShift = (semitones: number) => {
    setPitchShift(semitones)
    // In production, implement with Web Audio API pitch shifting
  }

  return (
    <div className="space-y-6">
      {/* Video Display */}
      {videoUrl && (
        <div className="rounded-lg overflow-hidden bg-black">
          <video
            ref={videoRef}
            src={videoUrl}
            className="w-full aspect-video"
            playsInline
            muted
          />
        </div>
      )}

      {/* Quality Metrics */}
      {qualityMetrics && (
        <div className="grid grid-cols-4 gap-4 text-sm">
          <div className="glass rounded-lg p-3 text-center">
            <div className="text-gray-400">SNR</div>
            <div className="text-xl font-bold text-green-400">
              {qualityMetrics.snr_db.toFixed(1)} dB
            </div>
          </div>
          <div className="glass rounded-lg p-3 text-center">
            <div className="text-gray-400">SDR</div>
            <div className="text-xl font-bold text-blue-400">
              {qualityMetrics.sdr_db.toFixed(1)} dB
            </div>
          </div>
          <div className="glass rounded-lg p-3 text-center">
            <div className="text-gray-400">Freq Corr</div>
            <div className="text-xl font-bold text-purple-400">
              {(qualityMetrics.frequency_correlation * 100).toFixed(0)}%
            </div>
          </div>
          <div className="glass rounded-lg p-3 text-center">
            <div className="text-gray-400">Vocal Supp</div>
            <div className="text-xl font-bold text-pink-400">
              {qualityMetrics.vocal_suppression_db.toFixed(0)} dB
            </div>
          </div>
        </div>
      )}

      {/* Lyrics Display */}
      <div 
        ref={lyricsContainerRef}
        className="h-80 overflow-y-auto glass rounded-lg p-8 scroll-smooth"
      >
        <AnimatePresence>
          {lyrics.map((line, index) => renderLyricLine(line, index))}
        </AnimatePresence>
      </div>

      {/* Waveform */}
      <div className="glass rounded-lg p-4">
        <div ref={waveformRef} />
      </div>

      {/* Spectrogram */}
      {showSpectrogram && (
        <div className="glass rounded-lg p-4">
          <div ref={spectrogramRef} />
        </div>
      )}

      {/* Controls */}
      <div className="space-y-4">
        {/* Playback Controls */}
        <div className="flex items-center justify-center gap-4">
          <button
            onClick={togglePlayPause}
            className="p-4 rounded-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 transition-all duration-300"
          >
            {isPlaying ? (
              <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zM7 8a1 1 0 012 0v4a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v4a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            ) : (
              <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" />
              </svg>
            )}
          </button>
        </div>

        {/* Advanced Controls */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {/* Highlight Mode */}
          <div className="glass rounded-lg p-3">
            <label className="text-sm text-gray-400 block mb-1">Highlight Mode</label>
            <select
              value={highlightMode}
              onChange={(e) => setHighlightMode(e.target.value as HighlightMode)}
              className="w-full bg-gray-800 rounded px-2 py-1 text-sm"
            >
              <option value="line">Line</option>
              <option value="word">Word</option>
              <option value="syllable">Syllable</option>
              <option value="karaoke">Karaoke Fill</option>
            </select>
          </div>

          {/* Tempo Control */}
          <div className="glass rounded-lg p-3">
            <label className="text-sm text-gray-400 block mb-1">
              Tempo: {tempo.toFixed(2)}x
            </label>
            <input
              type="range"
              min="0.5"
              max="1.5"
              step="0.05"
              value={tempo}
              onChange={(e) => handleTempoChange(parseFloat(e.target.value))}
              className="w-full"
            />
          </div>

          {/* Pitch Shift */}
          <div className="glass rounded-lg p-3">
            <label className="text-sm text-gray-400 block mb-1">
              Pitch: {pitchShift > 0 ? '+' : ''}{pitchShift} semitones
            </label>
            <input
              type="range"
              min="-6"
              max="6"
              step="1"
              value={pitchShift}
              onChange={(e) => handlePitchShift(parseInt(e.target.value))}
              className="w-full"
            />
          </div>

          {/* Visualization Toggle */}
          <div className="glass rounded-lg p-3">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={showSpectrogram}
                onChange={(e) => setShowSpectrogram(e.target.checked)}
                className="rounded"
              />
              <span className="text-sm text-gray-400">Spectrogram</span>
            </label>
          </div>
        </div>

        {/* Time Display */}
        <div className="flex justify-between text-sm text-gray-400">
          <span>{formatTime(currentTime)}</span>
          <span>{formatTime(duration)}</span>
        </div>
      </div>
    </div>
  )
}

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  const ms = Math.floor((seconds % 1) * 100)
  return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(2, '0')}`
}