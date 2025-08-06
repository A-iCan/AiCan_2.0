'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import WaveSurfer from 'wavesurfer.js'
import RegionsPlugin from 'wavesurfer.js/dist/plugins/regions'
import TimelinePlugin from 'wavesurfer.js/dist/plugins/timeline'
import SpectrogramPlugin from 'wavesurfer.js/dist/plugins/spectrogram'
import { 
  PlayIcon, 
  PauseIcon, 
  ArrowDownTrayIcon,
  SpeakerWaveIcon,
  SpeakerXMarkIcon,
  ArrowPathIcon,
  AdjustmentsHorizontalIcon,
  MicrophoneIcon,
  MusicalNoteIcon,
} from '@heroicons/react/24/solid'

interface SyllableTiming {
  text: string
  start: number
  end: number
  confidence: number
}

interface EnhancedLyricLine {
  time: number
  end: number
  text: string
  duration: number
  syllables?: SyllableTiming[]
  confidence?: number
  isChorus?: boolean
  isLabel?: boolean
  has_breath_after?: boolean
}

interface QualityMetrics {
  snr_db: number
  sdr_db: number
  frequency_correlation: number
  quality_score: number
}

interface EnhancedKaraokeData {
  audioUrl: string
  videoUrl?: string
  lyrics: EnhancedLyricLine[]
  metadata: {
    title: string
    artist?: string
    duration: number
    tempo?: number
    key?: string
    language?: string
  }
  processing?: {
    vocalRemovalQuality: string
    audioQualityPreserved: boolean
    backingVocalsRetained: boolean
    processingTime: number
  }
  qualityMetrics?: QualityMetrics
  vocalTiming?: Array<{
    time: number
    type: string
    strength: number
    pitch?: number
    confidence: number
  }>
}

interface KaraokePlayerEnhancedProps {
  data: EnhancedKaraokeData
}

type HighlightMode = 'line' | 'word' | 'syllable' | 'karaoke'

export default function KaraokePlayerEnhanced({ data }: KaraokePlayerEnhancedProps) {
  const waveformRef = useRef<HTMLDivElement>(null)
  const spectrogramRef = useRef<HTMLDivElement>(null)
  const wavesurfer = useRef<WaveSurfer | null>(null)
  const videoRef = useRef<HTMLVideoElement>(null)
  const lyricsContainerRef = useRef<HTMLDivElement>(null)
  const animationFrameRef = useRef<number>()
  
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [volume, setVolume] = useState(0.8)
  const [isMuted, setIsMuted] = useState(false)
  const [currentLyricIndex, setCurrentLyricIndex] = useState(-1)
  const [highlightMode, setHighlightMode] = useState<HighlightMode>('karaoke')
  const [showAdvancedControls, setShowAdvancedControls] = useState(false)
  const [pitchShift, setPitchShift] = useState(0)
  const [tempoScale, setTempoScale] = useState(1.0)
  const [showSpectrogram, setShowSpectrogram] = useState(false)
  const [micActive, setMicActive] = useState(false)

  // High-precision time tracking
  const updateTimeTracking = useCallback(() => {
    if (wavesurfer.current && isPlaying) {
      const preciseTIme = wavesurfer.current.getCurrentTime()
      setCurrentTime(preciseTIme)
      
      // Update lyric index with look-ahead for smooth transitions
      const lookAhead = 0.05 // 50ms look-ahead
      const currentLyric = data.lyrics.findIndex((lyric, index) => {
        const nextLyric = data.lyrics[index + 1]
        return preciseTIme + lookAhead >= lyric.time && 
               (!nextLyric || preciseTIme + lookAhead < nextLyric.time)
      })
      
      if (currentLyric !== currentLyricIndex) {
        setCurrentLyricIndex(currentLyric)
        
        // Auto-scroll to current lyric
        if (lyricsContainerRef.current && currentLyric >= 0) {
          const lyricElements = lyricsContainerRef.current.querySelectorAll('.lyric-line')
          const currentElement = lyricElements[currentLyric] as HTMLElement
          if (currentElement) {
            currentElement.scrollIntoView({
              behavior: 'smooth',
              block: 'center'
            })
          }
        }
      }
      
      // Continue animation
      animationFrameRef.current = requestAnimationFrame(updateTimeTracking)
    }
  }, [isPlaying, currentLyricIndex, data.lyrics])

  useEffect(() => {
    if (!waveformRef.current) return

    // Initialize WaveSurfer with enhanced options
    wavesurfer.current = WaveSurfer.create({
      container: waveformRef.current,
      waveColor: '#8b5cf6',
      progressColor: '#d946ef',
      cursorColor: '#ec4899',
      barWidth: 3,
      barRadius: 3,
      cursorWidth: 2,
      height: 100,
      barGap: 3,
      normalize: true,
      backend: 'WebAudio',
      mediaControls: false,
      interact: true,
      dragToSeek: true,
      hideScrollbar: false,
      autoCenter: true,
      autoScroll: true,
      minPxPerSec: 50,
      // splitChannels: false, // Removed - not a valid option in WaveSurfer v7
      sampleRate: 48000, // High quality
    })

    // Add timeline plugin
    const timeline = wavesurfer.current.registerPlugin(
      TimelinePlugin.create({
        height: 20,
        insertPosition: 'beforebegin',
        timeInterval: 5,
        primaryLabelInterval: 10,
        secondaryLabelInterval: 5,
        style: {
          fontSize: '10px',
          color: '#666',
        },
      })
    )

    // Add regions for verses/chorus
    const regions = wavesurfer.current.registerPlugin(RegionsPlugin.create())
    
    // Mark chorus sections
    data.lyrics.forEach((lyric, index) => {
      if (lyric.isChorus) {
        regions.addRegion({
          start: lyric.time,
          end: lyric.end || lyric.time + lyric.duration,
          color: 'rgba(139, 92, 246, 0.1)',
          drag: false,
          resize: false,
        })
      }
    })

    // Load audio
    wavesurfer.current.load(data.audioUrl)

    // Event handlers
    wavesurfer.current.on('ready', () => {
      setDuration(wavesurfer.current!.getDuration())
      
      // Add spectrogram if enabled
      if (showSpectrogram && spectrogramRef.current) {
        wavesurfer.current!.registerPlugin(
          SpectrogramPlugin.create({
            container: spectrogramRef.current,
            height: 200,
            labelsColor: '#ffffff',
            colorMap: [
              [0, 0, 0, 1],
              [0.1, 0.5, 0, 1],
              [0.2, 1, 0, 1],
              [0.3, 1, 0.5, 1],
              [0.4, 1, 1, 1],
              [0.5, 0, 1, 1],
              [0.6, 0, 0.5, 1],
              [0.7, 0, 0, 1],
              [0.8, 0.5, 0, 1],
              [0.9, 1, 0, 1],
              [1, 1, 1, 1],
            ],
          })
        )
      }
    })

    wavesurfer.current.on('play', () => {
      setIsPlaying(true)
      animationFrameRef.current = requestAnimationFrame(updateTimeTracking)
    })
    
    wavesurfer.current.on('pause', () => {
      setIsPlaying(false)
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    })

    wavesurfer.current.on('seeking', (progress) => {
      const time = progress * wavesurfer.current!.getDuration()
      setCurrentTime(time)
      if (videoRef.current) {
        videoRef.current.currentTime = time
      }
    })

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
      wavesurfer.current?.destroy()
    }
  }, [data.audioUrl, showSpectrogram, updateTimeTracking])

  // Sync video with audio
  useEffect(() => {
    if (videoRef.current && wavesurfer.current) {
      if (isPlaying) {
        videoRef.current.play()
      } else {
        videoRef.current.pause()
      }
      
      // Sync video time with small offset to compensate for processing delay
      const syncOffset = 0.02 // 20ms offset
      videoRef.current.currentTime = currentTime - syncOffset
    }
  }, [isPlaying, currentTime])

  // Calculate precise progress for current lyric
  const getCurrentLyricProgress = useCallback(() => {
    if (currentLyricIndex < 0 || currentLyricIndex >= data.lyrics.length) return { line: 0, syllables: [] }
    
    const currentLyric = data.lyrics[currentLyricIndex]
    const lineProgress = (currentTime - currentLyric.time) / currentLyric.duration
    
    // Calculate syllable progress if available
    let syllableProgress: number[] = []
    if (currentLyric.syllables && highlightMode === 'syllable') {
      syllableProgress = currentLyric.syllables.map(syllable => {
        if (currentTime < syllable.start) return 0
        if (currentTime > syllable.end) return 1
        return (currentTime - syllable.start) / (syllable.end - syllable.start)
      })
    }
    
    return {
      line: Math.min(Math.max(lineProgress, 0), 1),
      syllables: syllableProgress
    }
  }, [currentLyricIndex, currentTime, data.lyrics, highlightMode])

  // Render lyric with advanced highlighting
  const renderLyricText = useCallback((lyric: EnhancedLyricLine, isActive: boolean, progress: { line: number, syllables: number[] }) => {
    if (highlightMode === 'line' || !isActive) {
      return (
        <span className="relative z-10">
          {lyric.text}
        </span>
      )
    }
    
    if (highlightMode === 'word') {
      const words = lyric.text.split(' ')
      const wordsProgress = progress.line * words.length
      
      return (
        <span className="relative z-10">
          {words.map((word, idx) => (
            <span
              key={idx}
              className={`transition-all duration-200 ${
                idx < wordsProgress ? 'text-white drop-shadow-glow' : ''
              }`}
              style={{
                textShadow: idx < wordsProgress
                  ? '0 0 20px rgba(168, 85, 247, 0.8), 0 0 40px rgba(217, 70, 239, 0.5)'
                  : 'none'
              }}
            >
              {word}{idx < words.length - 1 ? ' ' : ''}
            </span>
          ))}
        </span>
      )
    }
    
    if (highlightMode === 'syllable' && lyric.syllables) {
      return (
        <span className="relative z-10">
          {lyric.syllables.map((syllable, idx) => (
            <span
              key={idx}
              className={`transition-all duration-100 ${
                progress.syllables[idx] > 0 ? 'text-white drop-shadow-glow' : ''
              }`}
              style={{
                textShadow: progress.syllables[idx] > 0
                  ? `0 0 ${20 * progress.syllables[idx]}px rgba(168, 85, 247, ${0.8 * progress.syllables[idx]})`
                  : 'none',
                transform: `scale(${1 + 0.1 * progress.syllables[idx]})`,
                display: 'inline-block'
              }}
            >
              {syllable.text}
            </span>
          ))}
        </span>
      )
    }
    
    // Karaoke mode - character by character
    const charProgress = progress.line * lyric.text.length
    return (
      <span className="relative z-10">
        {lyric.text.split('').map((char, idx) => (
          <span
            key={idx}
            className={`transition-all duration-100 ${
              idx < charProgress ? 'text-white' : 'text-gray-300'
            }`}
            style={{
              textShadow: idx < charProgress
                ? '0 0 20px rgba(168, 85, 247, 0.8), 0 0 10px rgba(217, 70, 239, 0.6)'
                : 'none',
              transform: `scale(${idx < charProgress ? 1.05 : 1})`,
              display: 'inline-block'
            }}
          >
            {char}
          </span>
        ))}
      </span>
    )
  }, [highlightMode])

  const togglePlayPause = () => {
    wavesurfer.current?.playPause()
  }

  const handleVolumeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newVolume = parseFloat(e.target.value)
    setVolume(newVolume)
    wavesurfer.current?.setVolume(newVolume)
    if (videoRef.current) {
      videoRef.current.volume = newVolume
    }
  }

  const toggleMute = () => {
    if (isMuted) {
      wavesurfer.current?.setVolume(volume)
      if (videoRef.current) videoRef.current.volume = volume
    } else {
      wavesurfer.current?.setVolume(0)
      if (videoRef.current) videoRef.current.volume = 0
    }
    setIsMuted(!isMuted)
  }

  const restart = () => {
    wavesurfer.current?.seekTo(0)
    if (videoRef.current) {
      videoRef.current.currentTime = 0
    }
  }

  const handlePitchShift = (value: number) => {
    setPitchShift(value)
    // In production, would apply pitch shift using Web Audio API
  }

  const handleTempoChange = (value: number) => {
    setTempoScale(value)
    if (wavesurfer.current) {
      wavesurfer.current.setPlaybackRate(value)
    }
  }

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    const ms = Math.floor((seconds % 1) * 100)
    return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(2, '0')}`
  }

  const progress = getCurrentLyricProgress()

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="glass rounded-2xl p-8 space-y-6"
    >
      {/* Header */}
      <div className="text-center">
        <h2 className="text-4xl font-bold mb-2 bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
          {data.metadata.title}
        </h2>
        {data.metadata.artist && (
          <p className="text-xl text-gray-300">{data.metadata.artist}</p>
        )}
        <div className="flex justify-center gap-4 mt-2 text-sm text-gray-400">
          {data.metadata.tempo && <span>♩ = {data.metadata.tempo} BPM</span>}
          {data.metadata.key && <span>Key: {data.metadata.key}</span>}
          {data.metadata.language && <span>Language: {data.metadata.language}</span>}
        </div>
      </div>

      {/* Quality Indicators */}
      {data.qualityMetrics && (
        <div className="flex justify-center gap-6 text-sm">
          <div className="text-center">
            <div className="text-green-400 font-semibold">
              {data.qualityMetrics.quality_score.toFixed(1)}/100
            </div>
            <div className="text-gray-500">Quality Score</div>
          </div>
          <div className="text-center">
            <div className="text-blue-400 font-semibold">
              {data.qualityMetrics.snr_db.toFixed(1)} dB
            </div>
            <div className="text-gray-500">SNR</div>
          </div>
          <div className="text-center">
            <div className="text-purple-400 font-semibold">
              {(data.qualityMetrics.frequency_correlation * 100).toFixed(0)}%
            </div>
            <div className="text-gray-500">Freq Accuracy</div>
          </div>
        </div>
      )}

      {/* Video Display */}
      {data.videoUrl && (
        <div className="relative rounded-lg overflow-hidden">
          <video
            ref={videoRef}
            src={data.videoUrl}
            className="w-full aspect-video bg-black"
            playsInline
            muted={isMuted}
          />
          {/* Video overlay with current lyric */}
          {currentLyricIndex >= 0 && (
            <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/80 to-transparent">
              <p className="text-center text-2xl font-bold text-white drop-shadow-lg">
                {data.lyrics[currentLyricIndex].text}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Lyrics Display with Enhanced Highlighting */}
      <div 
        ref={lyricsContainerRef}
        className="relative h-80 overflow-y-auto glass rounded-lg p-6 scrollbar-thin scrollbar-thumb-purple-600"
      >
        <AnimatePresence>
          <div className="space-y-6">
            {data.lyrics.map((lyric, index) => {
              const isActive = index === currentLyricIndex
              const isPast = index < currentLyricIndex
              const isFuture = index > currentLyricIndex
              
              return (
                <motion.div
                  key={index}
                  className={`lyric-line text-center transition-all duration-300 ${
                    isActive ? 'scale-110' : isPast ? 'scale-95 opacity-50' : 'scale-100'
                  }`}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ 
                    opacity: 1, 
                    y: 0,
                    filter: isActive ? 'brightness(1.2)' : 'brightness(1)'
                  }}
                  transition={{ delay: index * 0.02 }}
                >
                  {lyric.isLabel ? (
                    <span className="text-sm text-purple-400 uppercase tracking-wide font-semibold">
                      {lyric.text}
                    </span>
                  ) : (
                    <div className="relative inline-block">
                      {/* Background highlight effect */}
                      {isActive && (
                        <>
                          <motion.div
                            className="absolute inset-0 bg-gradient-to-r from-purple-600/30 to-pink-600/30 blur-xl"
                            initial={{ scaleX: 0 }}
                            animate={{ scaleX: progress.line }}
                            style={{ originX: 0 }}
                          />
                          <motion.div
                            className="absolute inset-0 bg-gradient-to-r from-purple-500/20 to-pink-500/20"
                            initial={{ scaleX: 0 }}
                            animate={{ scaleX: progress.line }}
                            style={{ originX: 0 }}
                          />
                        </>
                      )}
                      
                      {/* Lyric text */}
                      <p className={`relative inline-block ${
                        isActive ? 'text-2xl font-bold' : 'text-lg'
                      } ${isPast ? 'text-gray-500' : isFuture ? 'text-gray-400' : 'text-gray-300'}`}>
                        {renderLyricText(lyric, isActive, progress)}
                        
                        {/* Confidence indicator */}
                        {lyric.confidence && lyric.confidence < 0.8 && (
                          <span className="ml-1 text-xs text-yellow-400 align-super">?</span>
                        )}
                        
                        {/* Chorus indicator */}
                        {lyric.isChorus && (
                          <span className="ml-2 text-xs text-purple-400 align-super">
                            ♪♪
                          </span>
                        )}
                        
                        {/* Breath indicator */}
                        {lyric.has_breath_after && (
                          <span className="ml-1 text-xs text-blue-400 align-super">
                            ◦
                          </span>
                        )}
                      </p>
                    </div>
                  )}
                </motion.div>
              )
            })}
          </div>
        </AnimatePresence>
      </div>

      {/* Waveform */}
      <div className="space-y-2">
        <div ref={waveformRef} className="rounded-lg overflow-hidden" />
        {showSpectrogram && (
          <div ref={spectrogramRef} className="rounded-lg overflow-hidden bg-black" />
        )}
      </div>

      {/* Enhanced Controls */}
      <div className="space-y-4">
        {/* Time Display */}
        <div className="flex justify-between text-sm text-gray-400 font-mono">
          <span>{formatTime(currentTime)}</span>
          <span>{formatTime(duration)}</span>
        </div>

        {/* Main Playback Controls */}
        <div className="flex items-center justify-center gap-4">
          <button
            onClick={restart}
            className="p-2 rounded-full bg-gray-800 hover:bg-gray-700 transition-all hover:scale-105"
          >
            <ArrowPathIcon className="w-5 h-5" />
          </button>

          <button
            onClick={togglePlayPause}
            className="p-4 rounded-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 transition-all duration-300 transform hover:scale-110 shadow-lg hover:shadow-purple-500/50"
          >
            {isPlaying ? (
              <PauseIcon className="w-8 h-8" />
            ) : (
              <PlayIcon className="w-8 h-8" />
            )}
          </button>

          <button
            onClick={toggleMute}
            className="p-2 rounded-full bg-gray-800 hover:bg-gray-700 transition-all hover:scale-105"
          >
            {isMuted ? (
              <SpeakerXMarkIcon className="w-5 h-5" />
            ) : (
              <SpeakerWaveIcon className="w-5 h-5" />
            )}
          </button>

          <button
            onClick={() => setMicActive(!micActive)}
            className={`p-2 rounded-full transition-all hover:scale-105 ${
              micActive ? 'bg-red-600 hover:bg-red-700' : 'bg-gray-800 hover:bg-gray-700'
            }`}
          >
            <MicrophoneIcon className="w-5 h-5" />
          </button>

          <button
            onClick={() => setShowAdvancedControls(!showAdvancedControls)}
            className="p-2 rounded-full bg-gray-800 hover:bg-gray-700 transition-all hover:scale-105"
          >
            <AdjustmentsHorizontalIcon className="w-5 h-5" />
          </button>
        </div>

        {/* Volume Control */}
        <div className="flex items-center gap-4">
          <SpeakerWaveIcon className="w-5 h-5 text-gray-400" />
          <input
            type="range"
            min="0"
            max="1"
            step="0.01"
            value={isMuted ? 0 : volume}
            onChange={handleVolumeChange}
            className="flex-1 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer slider"
          />
          <span className="text-sm text-gray-400 w-12 text-right">
            {Math.round((isMuted ? 0 : volume) * 100)}%
          </span>
        </div>

        {/* Advanced Controls */}
        <AnimatePresence>
          {showAdvancedControls && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="space-y-4 overflow-hidden"
            >
              {/* Highlight Mode Selector */}
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">Highlight Mode</span>
                <div className="flex gap-2">
                  {(['line', 'word', 'syllable', 'karaoke'] as HighlightMode[]).map(mode => (
                    <button
                      key={mode}
                      onClick={() => setHighlightMode(mode)}
                      className={`px-3 py-1 rounded text-sm transition-all ${
                        highlightMode === mode
                          ? 'bg-purple-600 text-white'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }`}
                    >
                      {mode.charAt(0).toUpperCase() + mode.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {/* Pitch Shift */}
              <div className="flex items-center gap-4">
                <MusicalNoteIcon className="w-5 h-5 text-gray-400" />
                <span className="text-sm text-gray-400 w-20">Pitch</span>
                <input
                  type="range"
                  min="-12"
                  max="12"
                  step="1"
                  value={pitchShift}
                  onChange={(e) => handlePitchShift(parseFloat(e.target.value))}
                  className="flex-1 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer"
                />
                <span className="text-sm text-gray-400 w-12 text-right">
                  {pitchShift > 0 ? '+' : ''}{pitchShift}
                </span>
              </div>

              {/* Tempo Control */}
              <div className="flex items-center gap-4">
                <span className="text-sm text-gray-400 w-20">Tempo</span>
                <input
                  type="range"
                  min="0.5"
                  max="2.0"
                  step="0.05"
                  value={tempoScale}
                  onChange={(e) => handleTempoChange(parseFloat(e.target.value))}
                  className="flex-1 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer"
                />
                <span className="text-sm text-gray-400 w-12 text-right">
                  {(tempoScale * 100).toFixed(0)}%
                </span>
              </div>

              {/* Visualization Toggle */}
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">Show Spectrogram</span>
                <button
                  onClick={() => setShowSpectrogram(!showSpectrogram)}
                  className={`w-12 h-6 rounded-full transition-colors ${
                    showSpectrogram ? 'bg-purple-600' : 'bg-gray-700'
                  }`}
                >
                  <div className={`w-5 h-5 bg-white rounded-full transition-transform ${
                    showSpectrogram ? 'translate-x-6' : 'translate-x-0.5'
                  }`} />
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Download Options */}
        <div className="flex justify-center gap-4 pt-4">
          <a
            href={data.audioUrl}
            download={`${data.metadata.title} - Karaoke.mp3`}
            className="flex items-center gap-2 px-6 py-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition-all hover:scale-105"
          >
            <ArrowDownTrayIcon className="w-5 h-5" />
            Download Audio
          </a>
          {data.videoUrl && (
            <a
              href={data.videoUrl}
              download={`${data.metadata.title} - Karaoke.mp4`}
              className="flex items-center gap-2 px-6 py-3 bg-purple-800 hover:bg-purple-700 rounded-lg transition-all hover:scale-105"
            >
              <ArrowDownTrayIcon className="w-5 h-5" />
              Download Video
            </a>
          )}
        </div>

        {/* Processing Info */}
        {data.processing && (
          <div className="text-center text-xs text-gray-500 space-y-1">
            <p>Vocal Removal: {data.processing.vocalRemovalQuality}</p>
            <p>Processing Time: {data.processing.processingTime.toFixed(1)}s</p>
            <p>Backing Vocals: {data.processing.backingVocalsRetained ? 'Preserved' : 'Removed'}</p>
          </div>
        )}
      </div>
    </motion.div>
  )
}