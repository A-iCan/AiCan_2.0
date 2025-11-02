'use client'

import React, { useState, useRef, useEffect } from 'react'
import { PaperAirplaneIcon, MicrophoneIcon, PhotoIcon } from '@heroicons/react/24/outline'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  type?: 'text' | 'flight_search' | 'booking_intent'
  metadata?: {
    searchQuery?: string
    flightResults?: any[]
    confidence?: number
  }
}

interface ChatInterfaceProps {
  onFlightSearch?: (query: string) => Promise<any[]>
  onBookingIntent?: (flight: any) => void
  className?: string
}

export default function ChatInterface({ 
  onFlightSearch, 
  onBookingIntent, 
  className = "" 
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: "Hello! I'm your AI travel assistant. I can help you find flights, plan trips, and even build itineraries from your social media posts. What can I help you with today?",
      timestamp: new Date(),
      type: 'text'
    }
  ])
  
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [conversationMemory, setConversationMemory] = useState<any>({
    context: {},
    userPreferences: {},
    previousSearches: []
  })
  
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const processUserMessage = async (userInput: string): Promise<Message> => {
    // AI-powered intent detection similar to Kayak AI
    const lowerInput = userInput.toLowerCase()
    
    // Flight search intent detection
    if (lowerInput.includes('flight') || lowerInput.includes('fly') || lowerInput.includes('trip')) {
      const searchResults = await onFlightSearch?.(userInput) || []
      
      // Update conversation memory with search context
      setConversationMemory(prev => ({
        ...prev,
        context: { ...prev.context, lastSearch: userInput },
        previousSearches: [...prev.previousSearches.slice(-4), userInput]
      }))

      return {
        id: Date.now().toString(),
        role: 'assistant',
        content: searchResults.length > 0 
          ? `I found ${searchResults.length} flights for you. Here are the best options based on price and convenience:`
          : "I'm searching for flights based on your request. Let me find the best options for you.",
        timestamp: new Date(),
        type: 'flight_search',
        metadata: {
          searchQuery: userInput,
          flightResults: searchResults,
          confidence: 0.95
        }
      }
    }

    // Booking intent detection
    if (lowerInput.includes('book') || lowerInput.includes('purchase') || lowerInput.includes('buy')) {
      return {
        id: Date.now().toString(),
        role: 'assistant',
        content: "I can help you complete your booking! I'll guide you through the process step by step. Which flight would you like to book?",
        timestamp: new Date(),
        type: 'booking_intent',
        metadata: { confidence: 0.9 }
      }
    }

    // General conversation - simulate AI response
    return {
      id: Date.now().toString(),
      role: 'assistant',
      content: "I understand you're looking for travel assistance. Could you tell me more about your trip? For example, where would you like to go and when?",
      timestamp: new Date(),
      type: 'text',
      metadata: { confidence: 0.8 }
    }
  }

  const handleSendMessage = async () => {
    if (!input.trim() || isLoading) return

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
      type: 'text'
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      const assistantResponse = await processUserMessage(userMessage.content)
      setMessages(prev => [...prev, assistantResponse])
    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: "I'm having trouble processing your request right now. Please try again in a moment.",
        timestamp: new Date(),
        type: 'text'
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const handleImageUpload = () => {
    // Placeholder for image upload functionality (screenshot price checking)
    const fileInput = document.createElement('input')
    fileInput.type = 'file'
    fileInput.accept = 'image/*'
    fileInput.onchange = (e) => {
      const file = (e.target as HTMLInputElement).files?.[0]
      if (file) {
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'user',
          content: `📸 Uploaded screenshot: ${file.name}`,
          timestamp: new Date(),
          type: 'text'
        }])
        
        // Simulate screenshot analysis
        setTimeout(() => {
          setMessages(prev => [...prev, {
            id: Date.now().toString(),
            role: 'assistant',
            content: "I can analyze flight screenshots! I see you've uploaded an image. Let me check for better prices on those flights...",
            timestamp: new Date(),
            type: 'text',
            metadata: { confidence: 0.85 }
          }])
        }, 1000)
      }
    }
    fileInput.click()
  }

  const formatMessage = (message: Message) => {
    if (message.type === 'flight_search' && message.metadata?.flightResults?.length) {
      return (
        <div>
          <p className="mb-3">{message.content}</p>
          <div className="bg-blue-50 rounded-lg p-3 space-y-2">
            {message.metadata.flightResults.slice(0, 3).map((flight: any, index: number) => (
              <div key={index} className="flex justify-between items-center bg-white rounded p-2">
                <div>
                  <span className="font-semibold">{flight.airline}</span>
                  <span className="text-sm text-gray-600 ml-2">{flight.route}</span>
                </div>
                <span className="font-bold text-blue-600">${flight.price}</span>
              </div>
            ))}
          </div>
        </div>
      )
    }
    return <p>{message.content}</p>
  }

  return (
    <div className={`flex flex-col h-full bg-white rounded-xl shadow-lg ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">AiCan Fly Assistant</h2>
          <p className="text-sm text-gray-500">Powered by enterprise AI • Better than Kayak</p>
        </div>
        <div className="flex items-center space-x-2">
          {conversationMemory.previousSearches.length > 0 && (
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          )}
          <span className="text-xs text-gray-400">Context Memory Active</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                message.role === 'user'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-900'
              }`}
            >
              {formatMessage(message)}
              
              {/* Confidence indicator for AI responses */}
              {message.role === 'assistant' && message.metadata?.confidence && (
                <div className="mt-2 flex items-center space-x-1">
                  <div className={`w-2 h-2 rounded-full ${
                    message.metadata.confidence > 0.8 ? 'bg-green-500' : 
                    message.metadata.confidence > 0.6 ? 'bg-yellow-500' : 'bg-red-500'
                  }`} />
                  <span className="text-xs opacity-75">
                    {Math.round(message.metadata.confidence * 100)}% confidence
                  </span>
                </div>
              )}
              
              <div className="mt-1 text-xs opacity-75">
                {message.timestamp.toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}
        
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-2xl px-4 py-3 max-w-[80%]">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" />
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                <span className="text-sm text-gray-600 ml-2">AI is thinking...</span>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-gray-200">
        <div className="flex items-center space-x-2">
          <button
            onClick={handleImageUpload}
            className="p-2 rounded-lg bg-gray-100 hover:bg-gray-200 transition-colors"
            title="Upload screenshot for price checking"
          >
            <PhotoIcon className="w-5 h-5 text-gray-600" />
          </button>
          
          <button
            className="p-2 rounded-lg bg-gray-100 hover:bg-gray-200 transition-colors"
            title="Voice input (coming soon)"
          >
            <MicrophoneIcon className="w-5 h-5 text-gray-600" />
          </button>
          
          <div className="flex-1 relative">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me anything about flights, hotels, or travel..."
              className="w-full px-4 py-3 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
              disabled={isLoading}
            />
          </div>
          
          <button
            onClick={handleSendMessage}
            disabled={!input.trim() || isLoading}
            className="p-3 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <PaperAirplaneIcon className="w-5 h-5 text-white" />
          </button>
        </div>
        
        <div className="mt-2 text-xs text-gray-500 text-center">
          Enterprise AI • Context Memory • Screenshot Analysis • Voice Input
        </div>
      </div>
    </div>
  )
}