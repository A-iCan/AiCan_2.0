'use client'

import React, { useState, useEffect, useRef } from 'react'
import { type VietnameseLyrics, type LyricLine, type Syllable } from '@/lib/vietnamese-lyrics-api'

interface LyricsDisplayProps {
  lyrics: VietnameseLyrics | null
  currentTime: number // Current playback time in milliseconds
  onSeek?: (time: number) => void
  className?: string
  showTones?: boolean
  showPhonetics?: boolean
}

interface ToneColorMap {
  [key: number]: string
}

// Vietnamese tone colors for visual representation
const TONE_COLORS: ToneColorMap = {
  1: 'text-blue-500',    // ngang (level)
  2: 'text-red-500',     // sắc (rising)
  3: 'text-green-500',   // huyền (falling)
  4: 'text-yellow-500',  // hỏi (dipping-rising)
  5: 'text-purple-500',  // ngã (creaky rising)
  6: 'text-gray-400'     // nặng (heavy falling/no tone)
}

const TONE_NAMES: { [key: number]: string } = {
  1: 'ngang',
  2: 'sắc',
  3: 'huyền',
  4: 'hỏi',
  5: 'ngã',
  6: 'nặng'
}

export function LyricsDisplay({
  lyrics,
  currentTime,
  onSeek,
  className = '',
  showTones = true,
  showPhonetics = false
}: LyricsDisplayProps) {
  const [activeLine, setActiveLine] = useState<number>(-1)
  const [activeSyllable, setActiveSyllable] = useState<number>(-1)
  const containerRef = useRef<HTMLDivElement>(null)
  const activeLineRef = useRef<HTMLDivElement>(null)

  // Update active line and syllable based on current time
  useEffect(() => {
    if (!lyrics) return

    let newActiveLine = -1
    let newActiveSyllable = -1

    for (let i = 0; i < lyrics.lyrics.length; i++) {
      const line = lyrics.lyrics[i]
      
      if (currentTime >= line.startTime && currentTime < line.endTime) {
        newActiveLine = i
        
        // Find active syllable within the line
        for (let j = 0; j < line.syllables.length; j++) {
          const syllable = line.syllables[j]
          if (currentTime >= syllable.startTime && currentTime < syllable.endTime) {
            newActiveSyllable = j
            break
          }
        }
        break
      }
    }

    setActiveLine(newActiveLine)
    setActiveSyllable(newActiveSyllable)
  }, [currentTime, lyrics])

  // Auto-scroll to active line
  useEffect(() => {
    if (activeLineRef.current && containerRef.current) {
      const container = containerRef.current
      const activeElement = activeLineRef.current
      
      const containerTop = container.scrollTop
      const containerBottom = containerTop + container.clientHeight
      const elementTop = activeElement.offsetTop
      const elementBottom = elementTop + activeElement.clientHeight

      if (elementTop < containerTop || elementBottom > containerBottom) {
        activeElement.scrollIntoView({
          behavior: 'smooth',
          block: 'center'
        })
      }
    }
  }, [activeLine])

  const handleLineClick = (line: LyricLine) => {
    if (onSeek) {
      onSeek(line.startTime)
    }
  }

  const handleSyllableClick = (syllable: Syllable) => {
    if (onSeek) {
      onSeek(syllable.startTime)
    }
  }

  if (!lyrics) {
    return (
      <div className={`flex items-center justify-center p-8 text-gray-500 ${className}`}>
        <div className="text-center">
          <div className="text-4xl mb-2">🎤</div>
          <div>No lyrics available</div>
          <div className="text-sm mt-1">Lyrics will appear here during playback</div>
        </div>
      </div>
    )
  }

  return (
    <div className={`lyrics-display ${className}`}>
      {/* Header */}
      <div className="mb-6 text-center border-b border-gray-200 pb-4">
        <h2 className="text-2xl font-bold text-gray-800 mb-1">{lyrics.title}</h2>
        <p className="text-lg text-gray-600 mb-2">{lyrics.artist}</p>
        <div className="flex items-center justify-center gap-4 text-sm text-gray-500">
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
            {lyrics.metadata.dialect === 'north' ? 'Bắc' : 
             lyrics.metadata.dialect === 'south' ? 'Nam' : 'Trung'}
          </span>
          <span>{lyrics.metadata.syllableCount} syllables</span>
          {showTones && (
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 bg-green-500 rounded-full"></span>
              Tone aware
            </span>
          )}
        </div>
      </div>

      {/* Lyrics content */}
      <div 
        ref={containerRef}
        className="lyrics-content max-h-96 overflow-y-auto space-y-3 px-2"
      >
        {lyrics.lyrics.map((line, lineIndex) => (
          <div
            key={lineIndex}
            ref={lineIndex === activeLine ? activeLineRef : undefined}
            className={`lyrics-line p-3 rounded-lg cursor-pointer transition-all duration-200 ${
              lineIndex === activeLine
                ? 'bg-blue-50 border-l-4 border-blue-500 shadow-sm'
                : 'hover:bg-gray-50 border-l-4 border-transparent'
            }`}
            onClick={() => handleLineClick(line)}
          >
            {/* Line text with syllable highlighting */}
            <div className="flex flex-wrap gap-1 mb-2">
              {line.syllables.map((syllable, syllableIndex) => (
                <span
                  key={syllableIndex}
                  className={`syllable inline-block px-1 py-0.5 rounded cursor-pointer transition-all duration-150 ${
                    lineIndex === activeLine && syllableIndex === activeSyllable
                      ? 'bg-blue-200 font-bold scale-110'
                      : lineIndex === activeLine
                      ? 'bg-blue-100'
                      : 'hover:bg-gray-100'
                  } ${showTones ? TONE_COLORS[syllable.tone] : 'text-gray-800'}`}
                  onClick={(e) => {
                    e.stopPropagation()
                    handleSyllableClick(syllable)
                  }}
                  title={showTones ? `Tone: ${TONE_NAMES[syllable.tone]}` : undefined}
                >
                  {syllable.text}
                </span>
              ))}
            </div>

            {/* Phonetics (optional) */}
            {showPhonetics && (
              <div className="text-xs text-gray-500 font-mono">
                [{line.syllables.map(s => s.phonetic).join(' ')}]
              </div>
            )}

            {/* Timing info */}
            <div className="flex justify-between items-center text-xs text-gray-400 mt-1">
              <span>
                {Math.floor(line.startTime / 1000)}s - {Math.floor(line.endTime / 1000)}s
              </span>
              <span className="flex items-center gap-1">
                <span className={`w-2 h-2 rounded-full ${
                  line.confidence > 0.8 ? 'bg-green-400' :
                  line.confidence > 0.6 ? 'bg-yellow-400' : 'bg-red-400'
                }`}></span>
                {Math.round(line.confidence * 100)}%
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Controls */}
      <div className="mt-6 pt-4 border-t border-gray-200">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={showTones}
                onChange={() => {}}
                className="rounded"
                disabled
              />
              <span>Show tones</span>
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={showPhonetics}
                onChange={() => {}}
                className="rounded"
                disabled
              />
              <span>Show phonetics</span>
            </label>
          </div>
          
          <div className="text-gray-500">
            {lyrics.metadata.language} • {lyrics.metadata.toneMarking}
          </div>
        </div>
      </div>

      {/* Tone legend */}
      {showTones && (
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <div className="text-sm font-medium text-gray-700 mb-2">Vietnamese Tones:</div>
          <div className="grid grid-cols-3 gap-2 text-xs">
            {Object.entries(TONE_NAMES).map(([tone, name]) => (
              <div key={tone} className="flex items-center gap-2">
                <span className={`w-3 h-3 rounded-full ${TONE_COLORS[parseInt(tone)].replace('text-', 'bg-')}`}></span>
                <span className="capitalize">{name}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default LyricsDisplay