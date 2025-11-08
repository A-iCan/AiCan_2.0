'use client'

import { useEffect, useRef, useState } from 'react'
import { 
  PlayIcon, 
  PauseIcon, 
  ArrowDownTrayIcon,
  SpeakerWaveIcon,
  SpeakerXMarkIcon,
  ArrowPathIcon,
  LanguageIcon,
} from '@heroicons/react/24/solid'
import LyricsDisplay from './LyricsDisplay'
import { type VietnameseLyrics } from '@/lib/vietnamese-lyrics-api'

type WaveSurferInstance = {
  load: (url: string) => void
  destroy: () => void
  on: (event: string, callback: (...args: any[]) => void) => void
  getDuration: () => number
  getCurrentTime: () => number
  playPause: () => void
  setVolume: (volume: number) => void
  seekTo: (progress: number) => void
}

interface LyricLine {
  time: number
  text: string
  duration: number
  isChorus?: boolean
  isLabel?: boolean
  confidence?: number
}

interface KaraokePlayerProps {
  data: {
    audioUrl: string
    videoUrl?: string
    lyrics: LyricLine[]
    vietnameseLyrics?: VietnameseLyrics | null
    metadata: {
      title: string
      artist?: string
      duration: number
    }
  }
}

export default function KaraokePlayer({ data }: KaraokePlayerProps) {
  const waveformRef = useRef<HTMLDivElement>(null)
  const wavesurfer = useRef<WaveSurferInstance | null>(null)
  const videoRef = useRef<HTMLVideoElement>(null)
  
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [volume, setVolume] = useState(0.8)
  const [isMuted, setIsMuted] = useState(false)
  const [currentLyricIndex, setCurrentLyricIndex] = useState(-1)
  const [showVietnameseLyrics, setShowVietnameseLyrics] = useState(false)

  useEffect(() => {
    let isMounted = true
    let instance: WaveSurferInstance | null = null

    setIsPlaying(false)
    setCurrentTime(0)
    setDuration(0)

    async function initializeWaveform() {
      if (!waveformRef.current) return

      try {
        const WaveSurferModule = await import('wavesurfer.js')
        const WaveSurfer = WaveSurferModule.default

        if (!WaveSurfer || !isMounted || !waveformRef.current) return

        instance = WaveSurfer.create({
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
        }) as WaveSurferInstance

        wavesurfer.current = instance
        instance.load(data.audioUrl)

        instance.on('ready', () => {
          if (!isMounted || !wavesurfer.current) return
          setDuration(wavesurfer.current.getDuration())
        })

        instance.on('audioprocess', () => {
          if (!isMounted || !wavesurfer.current) return
          setCurrentTime(wavesurfer.current.getCurrentTime())
        })

        instance.on('play', () => {
          if (!isMounted) return
          setIsPlaying(true)
        })
        instance.on('pause', () => {
          if (!isMounted) return
          setIsPlaying(false)
        })
      } catch (error) {
        console.error('Failed to initialize waveform', error)
      }
    }

    initializeWaveform()

    return () => {
      isMounted = false
      instance?.destroy()
      wavesurfer.current = null
    }
  }, [data.audioUrl])

  useEffect(() => {
    // Sync video with audio if video exists
    if (videoRef.current && wavesurfer.current) {
      if (isPlaying) {
        videoRef.current.play()
      } else {
        videoRef.current.pause()
      }
    }
  }, [isPlaying])

  useEffect(() => {
    // Update current lyric based on time with smooth transitions
    const currentLyric = data.lyrics.findIndex((lyric, index) => {
      const nextLyric = data.lyrics[index + 1]
      return currentTime >= lyric.time && (!nextLyric || currentTime < nextLyric.time)
    })
    setCurrentLyricIndex(currentLyric)
  }, [currentTime, data.lyrics])

  // Calculate progress within current lyric for smooth highlighting
  const getCurrentLyricProgress = () => {
    if (currentLyricIndex < 0 || currentLyricIndex >= data.lyrics.length) return 0
    const currentLyric = data.lyrics[currentLyricIndex]
    const progress = (currentTime - currentLyric.time) / currentLyric.duration
    return Math.min(Math.max(progress, 0), 1)
  }

  const togglePlayPause = () => {
    if (!wavesurfer.current) return

    wavesurfer.current.playPause()
  }

  const handleVolumeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newVolume = parseFloat(e.target.value)
    setVolume(newVolume)
    if (!wavesurfer.current) return

    wavesurfer.current.setVolume(newVolume)
    if (videoRef.current) {
      videoRef.current.volume = newVolume
    }
  }

  const toggleMute = () => {
    if (!wavesurfer.current) return

    if (isMuted) {
      wavesurfer.current.setVolume(volume)
      if (videoRef.current) videoRef.current.volume = volume
    } else {
      wavesurfer.current.setVolume(0)
      if (videoRef.current) videoRef.current.volume = 0
    }
    setIsMuted(!isMuted)
  }

  const restart = () => {
    if (!wavesurfer.current) return

    wavesurfer.current.seekTo(0)
    if (videoRef.current) {
      videoRef.current.currentTime = 0
    }
  }

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  return (
    <div className="glass rounded-2xl p-8">
      <div className="mb-6">
        <h2 className="text-3xl font-bold mb-2">{data.metadata?.title || 'Karaoke Track'}</h2>
        {data.metadata?.artist && (
          <p className="text-gray-400">by {data.metadata.artist}</p>
        )}
      </div>

      {/* Video Display */}
      {data.videoUrl && (
        <div className="mb-6 rounded-lg overflow-hidden">
          <video
            ref={videoRef}
            src={data.videoUrl}
            className="w-full aspect-video bg-black"
            playsInline
          />
        </div>
      )}

      {/* Lyrics Toggle */}
      {data.vietnameseLyrics && (
        <div className="mb-4 flex justify-center">
          <div className="flex items-center gap-4 bg-gray-800/50 rounded-lg p-2">
            <button
              onClick={() => setShowVietnameseLyrics(false)}
              className={`px-4 py-2 rounded-md transition-colors ${
                !showVietnameseLyrics
                  ? 'bg-purple-600 text-white'
                  : 'text-gray-400 hover:text-gray-300'
              }`}
            >
              English Lyrics
            </button>
            <button
              onClick={() => setShowVietnameseLyrics(true)}
              className={`px-4 py-2 rounded-md transition-colors flex items-center gap-2 ${
                showVietnameseLyrics
                  ? 'bg-green-600 text-white'
                  : 'text-gray-400 hover:text-gray-300'
              }`}
            >
              <LanguageIcon className="w-4 h-4" />
              Vietnamese Lyrics
            </button>
          </div>
        </div>
      )}

      {/* Lyrics Display */}
      {showVietnameseLyrics && data.vietnameseLyrics ? (
        <div className="mb-6">
          <LyricsDisplay
            lyrics={data.vietnameseLyrics}
            currentTime={currentTime * 1000} // Convert to milliseconds
            onSeek={(time) => {
              const seekPosition = time / 1000 / duration // Convert to 0-1 range
              wavesurfer.current?.seekTo(seekPosition)
              if (videoRef.current) {
                videoRef.current.currentTime = time / 1000
              }
            }}
            showTones={true}
            showPhonetics={false}
            className="h-80"
          />
        </div>
      ) : (
        <div className="mb-6 h-64 overflow-y-auto glass rounded-lg p-6">
          <div className="space-y-4">
            {data.lyrics.map((lyric, index) => {
              const isActive = index === currentLyricIndex
              const isPast = index < currentLyricIndex
              const progress = isActive ? getCurrentLyricProgress() : 0
              
              return (
                <div
                  key={index}
                  className={`text-center transition-all duration-300 ${
                    isActive ? 'scale-110' : isPast ? 'scale-95 opacity-50' : 'scale-100'
                  }`}
                >
                  {lyric.isLabel ? (
                    <span className="text-sm text-purple-400 uppercase tracking-wide">
                      {lyric.text}
                    </span>
                  ) : (
                    <p className={`relative inline-block ${
                      isActive ? 'text-2xl font-bold' : 'text-lg'
                    } ${isPast ? 'text-gray-500' : 'text-gray-300'}`}>
                      {/* Background highlight */}
                      {isActive && (
                        <span
                          className="absolute inset-0 bg-gradient-to-r from-purple-600/30 to-pink-600/30 blur-sm"
                          style={{
                            width: `${progress * 100}%`,
                            transition: 'width 0.1s linear'
                          }}
                        />
                      )}
                      {/* Actual text */}
                      <span className="relative z-10">
                        {lyric.text.split('').map((char, charIndex) => {
                          const charProgress = progress * lyric.text.length
                          const isHighlighted = charIndex < charProgress
                          return (
                            <span
                              key={charIndex}
                              className={`transition-colors duration-200 ${
                                isActive && isHighlighted
                                  ? 'text-white drop-shadow-glow'
                                  : ''
                              }`}
                              style={{
                                textShadow: isActive && isHighlighted
                                  ? '0 0 20px rgba(168, 85, 247, 0.8)'
                                  : 'none'
                              }}
                            >
                              {char}
                            </span>
                          )
                        })}
                      </span>
                      {/* Chorus indicator */}
                      {lyric.isChorus && (
                        <span className="ml-2 text-xs text-purple-400 align-super">
                          ?
                        </span>
                      )}
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Waveform */}
      <div className="mb-6">
        <div ref={waveformRef} className="rounded-lg overflow-hidden" />
      </div>

      {/* Controls */}
      <div className="space-y-4">
        {/* Time Display */}
        <div className="flex justify-between text-sm text-gray-400">
          <span>{formatTime(currentTime)}</span>
          <span>{formatTime(duration)}</span>
        </div>

        {/* Playback Controls */}
        <div className="flex items-center justify-center gap-4">
          <button
            onClick={restart}
            className="p-2 rounded-full bg-gray-800 hover:bg-gray-700 transition-colors"
          >
            <ArrowPathIcon className="w-5 h-5" />
          </button>

          <button
            onClick={togglePlayPause}
            className="p-4 rounded-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 transition-all duration-300 transform hover:scale-105"
          >
            {isPlaying ? (
              <PauseIcon className="w-8 h-8" />
            ) : (
              <PlayIcon className="w-8 h-8" />
            )}
          </button>

          <button
            onClick={toggleMute}
            className="p-2 rounded-full bg-gray-800 hover:bg-gray-700 transition-colors"
          >
            {isMuted ? (
              <SpeakerXMarkIcon className="w-5 h-5" />
            ) : (
              <SpeakerWaveIcon className="w-5 h-5" />
            )}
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
        </div>

        {/* Download Button */}
        <div className="flex justify-center pt-4">
          <a
            href={data.audioUrl}
            download
            className="flex items-center gap-2 px-6 py-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors"
          >
            <ArrowDownTrayIcon className="w-5 h-5" />
            Download Karaoke Track
          </a>
        </div>
      </div>
    </div>
  )
}