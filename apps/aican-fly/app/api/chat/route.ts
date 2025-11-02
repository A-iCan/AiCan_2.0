import { NextRequest, NextResponse } from 'next/server'

// Conversation memory store (in production, this would be in a database)
const conversationMemory = new Map<string, {
  context: any
  userPreferences: any
  previousSearches: string[]
  sessionId: string
}>()

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  type?: 'text' | 'flight_search' | 'booking_intent'
  metadata?: any
}

interface ChatRequest {
  message: string
  sessionId: string
  conversationHistory: ChatMessage[]
}

// Enhanced AI flight search intent detection
function detectFlightSearchIntent(message: string): {
  isFlightSearch: boolean
  extractedInfo: {
    origin?: string
    destination?: string
    date?: string
    passengers?: number
    tripType?: 'one-way' | 'round-trip'
  }
} {
  const lowerMessage = message.toLowerCase()
  
  // Flight-related keywords
  const flightKeywords = [
    'flight', 'fly', 'trip', 'travel', 'book', 'plane', 'airport', 
    'departure', 'arrival', 'ticket', 'airline', 'journey'
  ]
  
  const isFlightSearch = flightKeywords.some(keyword => lowerMessage.includes(keyword))
  
  // Extract location information using common patterns
  const locationPattern = /(from|to|in|at)\s+([A-Za-z\s]+?)(?:\s|$|,|\.|to|from)/g
  const datePattern = /(tomorrow|today|next week|next month|\d{1,2}\/\d{1,2}|\d{1,2}th|\d{1,2}st|\d{1,2}nd)/g
  
  let extractedInfo: any = {}
  
  // Simple extraction logic (in production, use NLP libraries)
  const locations = []
  let match
  while ((match = locationPattern.exec(lowerMessage)) !== null) {
    locations.push(match[2].trim())
  }
  
  if (locations.length >= 2) {
    extractedInfo.origin = locations[0]
    extractedInfo.destination = locations[1]
  }
  
  // Extract dates
  const dateMatch = lowerMessage.match(datePattern)
  if (dateMatch) {
    extractedInfo.date = dateMatch[0]
  }
  
  // Extract passenger count
  const passengersMatch = lowerMessage.match(/(\d+)\s*(person|passenger|people|adult)/i)
  if (passengersMatch) {
    extractedInfo.passengers = parseInt(passengersMatch[1])
  }
  
  // Detect trip type
  if (lowerMessage.includes('round trip') || lowerMessage.includes('return')) {
    extractedInfo.tripType = 'round-trip'
  } else if (lowerMessage.includes('one way')) {
    extractedInfo.tripType = 'one-way'
  }
  
  return { isFlightSearch, extractedInfo }
}

// Generate contextual AI responses
function generateAIResponse(
  userMessage: string, 
  conversationContext: any,
  flightSearchResult?: any
): ChatMessage {
  const { isFlightSearch, extractedInfo } = detectFlightSearchIntent(userMessage)
  
  if (isFlightSearch) {
    let response = "I'll help you find the perfect flight! "
    
    // Contextual response based on extracted information
    if (extractedInfo.origin && extractedInfo.destination) {
      response += `I see you want to travel from ${extractedInfo.origin} to ${extractedInfo.destination}. `
    }
    
    if (extractedInfo.date) {
      response += `For ${extractedInfo.date}. `
    }
    
    if (extractedInfo.passengers) {
      response += `For ${extractedInfo.passengers} passenger${extractedInfo.passengers > 1 ? 's' : ''}. `
    }
    
    response += "Let me search for the best options with competitive pricing!"
    
    return {
      role: 'assistant',
      content: response,
      timestamp: new Date().toISOString(),
      type: 'flight_search',
      metadata: {
        extractedInfo,
        searchQuery: userMessage,
        confidence: 0.9,
        nextAction: 'search_flights'
      }
    }
  }
  
  // Handle booking intents
  if (userMessage.toLowerCase().includes('book') || userMessage.toLowerCase().includes('purchase')) {
    return {
      role: 'assistant',
      content: "I can help you complete your booking right away! I'll guide you through our streamlined booking process with real-time price protection. Which flight catches your eye?",
      timestamp: new Date().toISOString(),
      type: 'booking_intent',
      metadata: {
        confidence: 0.85,
        nextAction: 'initiate_booking'
      }
    }
  }
  
  // Handle price comparison requests
  if (userMessage.toLowerCase().includes('price') || userMessage.toLowerCase().includes('compare') || userMessage.toLowerCase().includes('cheaper')) {
    return {
      role: 'assistant',
      content: "I excel at finding the best prices! I can compare across Kayak, Expedia, Skyscanner, and direct airline booking to ensure you get the best deal. I can also analyze screenshots of flights you've found elsewhere to find better options.",
      timestamp: new Date().toISOString(),
      type: 'text',
      metadata: {
        confidence: 0.92,
        features: ['price_comparison', 'screenshot_analysis']
      }
    }
  }
  
  // Handle general travel questions
  const travelKeywords = ['travel', 'vacation', 'trip', 'holiday', 'destination']
  if (travelKeywords.some(keyword => userMessage.toLowerCase().includes(keyword))) {
    return {
      role: 'assistant',
      content: "I'm your complete travel assistant! I can help with flights, hotels, car rentals, and even build full itineraries from your social media inspiration. I also offer enterprise features like expense management integration and corporate travel policies. What aspect of your trip would you like to start with?",
      timestamp: new Date().toISOString(),
      type: 'text',
      metadata: {
        confidence: 0.88,
        capabilities: ['flights', 'hotels', 'cars', 'itinerary_planning', 'enterprise_features']
      }
    }
  }
  
  // Default conversational response
  const responses = [
    "I'm here to help make your travel planning effortless! I can search flights, compare prices, handle bookings, and even analyze screenshots for better deals. What would you like to explore?",
    "As your AI travel assistant, I offer enterprise-grade features like contextual memory, multi-platform price comparison, and seamless booking flows. How can I assist with your travel needs?",
    "I'm designed to outperform other travel assistants with advanced features like screenshot price analysis, social media trip planning, and real-time availability checking. What can I help you discover?"
  ]
  
  return {
    role: 'assistant',
    content: responses[Math.floor(Math.random() * responses.length)],
    timestamp: new Date().toISOString(),
    type: 'text',
    metadata: {
      confidence: 0.75,
      conversational: true
    }
  }
}

export async function POST(request: NextRequest) {
  try {
    const body: ChatRequest = await request.json()
    const { message, sessionId, conversationHistory } = body
    
    if (!message || !sessionId) {
      return NextResponse.json(
        { error: 'Message and session ID are required' },
        { status: 400 }
      )
    }
    
    // Get or create conversation memory
    let memory = conversationMemory.get(sessionId)
    if (!memory) {
      memory = {
        context: {},
        userPreferences: {},
        previousSearches: [],
        sessionId
      }
      conversationMemory.set(sessionId, memory)
    }
    
    // Update conversation memory with user preferences and context
    const { isFlightSearch, extractedInfo } = detectFlightSearchIntent(message)
    
    if (isFlightSearch) {
      memory.previousSearches.push(message)
      memory.context = { ...memory.context, ...extractedInfo }
      
      // Keep only last 5 searches for memory efficiency
      if (memory.previousSearches.length > 5) {
        memory.previousSearches = memory.previousSearches.slice(-5)
      }
    }
    
    // For flight searches, we could integrate with the existing flight search API
    let flightResults = null
    if (isFlightSearch && extractedInfo.origin && extractedInfo.destination) {
      try {
        // In a real implementation, call the flight search API
        // const flightResponse = await fetch('/api/flights/search', {
        //   method: 'POST',
        //   body: JSON.stringify({
        //     origin: extractedInfo.origin,
        //     destination: extractedInfo.destination,
        //     departDate: extractedInfo.date || new Date().toISOString().split('T')[0]
        //   })
        // })
        // flightResults = await flightResponse.json()
        
        // Simulate flight results for now
        flightResults = {
          flights: [
            { airline: "American Airlines", route: `${extractedInfo.origin} → ${extractedInfo.destination}`, price: 520, duration: "5h 30m" },
            { airline: "Delta", route: `${extractedInfo.origin} → ${extractedInfo.destination}`, price: 495, duration: "6h 15m" },
            { airline: "United", route: `${extractedInfo.origin} → ${extractedInfo.destination}`, price: 540, duration: "5h 45m" }
          ]
        }
      } catch (error) {
        console.error('Flight search error:', error)
      }
    }
    
    // Generate AI response
    const aiResponse = generateAIResponse(message, memory.context, flightResults)
    
    // Add flight results to response metadata if available
    if (flightResults) {
      aiResponse.metadata = {
        ...aiResponse.metadata,
        flightResults: flightResults.flights
      }
    }
    
    // Update memory
    conversationMemory.set(sessionId, memory)
    
    return NextResponse.json({
      message: aiResponse,
      conversationMemory: {
        contextActive: Object.keys(memory.context).length > 0,
        previousSearchCount: memory.previousSearches.length,
        capabilities: [
          'flight_search',
          'price_comparison', 
          'screenshot_analysis',
          'booking_assistance',
          'enterprise_features'
        ]
      }
    })
    
  } catch (error) {
    console.error('Chat API error:', error)
    return NextResponse.json(
      { 
        error: 'Failed to process chat message',
        message: {
          role: 'assistant',
          content: "I'm experiencing some technical difficulties. Please try again in a moment.",
          timestamp: new Date().toISOString(),
          type: 'text',
          metadata: { error: true }
        }
      },
      { status: 500 }
    )
  }
}

// Handle GET requests for health checks
export async function GET() {
  return NextResponse.json({
    status: 'active',
    service: 'AiCan Fly Chat API',
    capabilities: [
      'conversational_ai',
      'flight_search_intent',
      'context_memory',
      'multi_modal_support',
      'enterprise_features'
    ],
    version: '1.0.0'
  })
}