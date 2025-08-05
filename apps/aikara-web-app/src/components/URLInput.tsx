'use client'

import { useState } from 'react'
import { LinkIcon } from '@heroicons/react/24/outline'

interface URLInputProps {
  value: string
  onChange: (value: string) => void
  onSubmit: () => void
  disabled?: boolean
  placeholder?: string
}

export default function URLInput({ 
  value, 
  onChange, 
  onSubmit, 
  disabled = false,
  placeholder = "Enter YouTube URL"
}: URLInputProps) {
  const [isFocused, setIsFocused] = useState(false)

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !disabled) {
      onSubmit()
    }
  }

  return (
    <div className={`relative transition-all duration-300 ${isFocused ? 'scale-[1.02]' : ''}`}>
      <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
        <LinkIcon className={`h-5 w-5 transition-colors ${isFocused ? 'text-purple-400' : 'text-gray-400'}`} />
      </div>
      
      <input
        type="url"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyPress={handleKeyPress}
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
        disabled={disabled}
        placeholder={placeholder}
        className={`
          w-full pl-12 pr-4 py-4 
          bg-gray-800/50 backdrop-blur-sm
          border-2 rounded-lg
          text-white placeholder-gray-400
          transition-all duration-300
          ${isFocused 
            ? 'border-purple-500 shadow-lg shadow-purple-500/20' 
            : 'border-gray-700 hover:border-gray-600'
          }
          ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
          focus:outline-none
        `}
      />
      
      {value && !disabled && (
        <button
          onClick={() => onChange('')}
          className="absolute inset-y-0 right-0 pr-4 flex items-center text-gray-400 hover:text-gray-200"
        >
          <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      )}
    </div>
  )
}