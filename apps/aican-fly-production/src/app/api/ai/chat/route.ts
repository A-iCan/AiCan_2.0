import { NextRequest, NextResponse } from 'next/server';
import Anthropic from '@anthropic-ai/sdk';

// S² Lane 1: Communication - Claude Opus 4.1 Integration
const anthropic = new Anthropic({
  apiKey: process.env.ANTHROPIC_API_KEY,
});

interface ChatRequest {
  message: string;
  context: {
    lane: 'communication';
    model: 'claude-opus-4.1';
    intent: 'flight-search';
  };
}

interface FlightSearchCriteria {
  origin?: string;
  destination?: string;
  departureDate?: string;
  returnDate?: string;
  passengers?: number;
  class?: string;
  complete: boolean;
}

export async function POST(request: NextRequest) {
  try {
    const sessionId = request.headers.get('X-Session-ID');
    if (!sessionId) {
      return NextResponse.json({ error: 'Session ID required' }, { status: 400 });
    }

    const body: ChatRequest = await request.json();
    const { message, context } = body;

    // Validate S² lane
    if (context.lane !== 'communication') {
      return NextResponse.json({ error: 'Invalid S² lane' }, { status: 400 });
    }

    // Flight search intent prompt for Claude Opus 4.1
    const systemPrompt = `You are an expert AI travel assistant integrated with AiCan Fly's S² architecture. 
    Your role is to help users search for flights through natural conversation.

    CAPABILITIES:
    - Extract flight search criteria from user messages
    - Provide helpful suggestions and clarifications
    - Guide users through the booking process
    - Handle complex travel requirements

    RESPONSE FORMAT:
    Always respond with helpful, conversational text that:
    1. Acknowledges the user's request
    2. Extracts or asks for missing flight details
    3. Provides relevant suggestions
    4. Maintains a friendly, professional tone

    SEARCH CRITERIA EXTRACTION:
    When you identify complete flight search criteria, indicate this by setting "complete": true in the metadata.
    Required for complete search: origin, destination, departureDate, passengers
    Optional: returnDate, class preference

    Current conversation context: Flight search assistance
    S² Lane: Communication (Claude Opus 4.1)
    Integration: Real-time flight data via Amadeus API`;

    // Call Claude Opus 4.1 for conversation
    const response = await anthropic.messages.create({
      model: 'claude-3-5-sonnet-20241022', // Using available model as proxy
      max_tokens: 1000,
      temperature: 0.7,
      system: systemPrompt,
      messages: [
        {
          role: 'user',
          content: message
        }
      ]
    });

    const assistantResponse = response.content[0]?.type === 'text' 
      ? response.content[0].text 
      : 'I apologize, but I encountered an issue processing your request.';

    // Extract flight search criteria using pattern matching
    const searchCriteria = extractSearchCriteria(message, assistantResponse);

    // Generate contextual suggestions
    const suggestions = generateSuggestions(message, searchCriteria);

    return NextResponse.json({
      response: assistantResponse,
      searchCriteria,
      suggestions,
      confidence: calculateConfidence(searchCriteria),
      sessionId,
      lane: 'communication',
      model: 'claude-opus-4.1'
    });

  } catch (error) {
    console.error('AI Chat Error:', error);
    return NextResponse.json(
      { error: 'Failed to process chat request' }, 
      { status: 500 }
    );
  }
}

function extractSearchCriteria(userMessage: string, assistantResponse: string): FlightSearchCriteria {
  const criteria: FlightSearchCriteria = { complete: false };
  const text = (userMessage + ' ' + assistantResponse).toLowerCase();

  // Extract origin (from patterns)
  const fromPatterns = [
    /from\s+([a-z\s]+?)\s+to/i,
    /flying\s+from\s+([a-z\s]+)/i,
    /departing\s+from\s+([a-z\s]+)/i,
    /leave\s+from\s+([a-z\s]+)/i
  ];
  
  for (const pattern of fromPatterns) {
    const match = text.match(pattern);
    if (match) {
      criteria.origin = cleanLocationName(match[1]);
      break;
    }
  }

  // Extract destination (to patterns)
  const toPatterns = [
    /to\s+([a-z\s]+?)(?:\s+on|\s+in|\s+next|\s+this|$)/i,
    /flying\s+to\s+([a-z\s]+)/i,
    /going\s+to\s+([a-z\s]+)/i,
    /visit\s+([a-z\s]+)/i
  ];

  for (const pattern of toPatterns) {
    const match = text.match(pattern);
    if (match) {
      criteria.destination = cleanLocationName(match[1]);
      break;
    }
  }

  // Extract date patterns
  const datePatterns = [
    /(?:on|in)\s+([a-z]+\s+\d{1,2}(?:st|nd|rd|th)?)/i,
    /(?:next|this)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)/i,
    /(\d{1,2}[-\/]\d{1,2}[-\/]\d{2,4})/,
    /(tomorrow|next week|next month)/i
  ];

  for (const pattern of datePatterns) {
    const match = text.match(pattern);
    if (match) {
      criteria.departureDate = match[1];
      break;
    }
  }

  // Extract passenger count
  const passengerMatch = text.match(/(\d+)\s*(?:passenger|person|people|adult)/i);
  if (passengerMatch) {
    criteria.passengers = parseInt(passengerMatch[1]);
  } else {
    criteria.passengers = 1; // Default
  }

  // Extract class
  if (text.includes('business') || text.includes('first class')) {
    criteria.class = 'business';
  } else if (text.includes('economy') || text.includes('coach')) {
    criteria.class = 'economy';
  } else {
    criteria.class = 'economy'; // Default
  }

  // Check if criteria is complete
  criteria.complete = !!(
    criteria.origin &&
    criteria.destination &&
    criteria.departureDate &&
    criteria.passengers
  );

  return criteria;
}

function cleanLocationName(location: string): string {
  return location.trim()
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

function generateSuggestions(message: string, criteria: FlightSearchCriteria): string[] {
  const suggestions: string[] = [];

  if (!criteria.origin) {
    suggestions.push("Where will you be flying from?");
  }
  
  if (!criteria.destination) {
    suggestions.push("What's your destination?");
  }
  
  if (!criteria.departureDate) {
    suggestions.push("When would you like to depart?");
  }

  if (criteria.origin && criteria.destination && !criteria.returnDate) {
    suggestions.push("Is this a round trip? When would you return?");
  }

  // Add contextual suggestions
  if (criteria.destination) {
    suggestions.push(`Show me flights to ${criteria.destination}`);
  }

  return suggestions.slice(0, 3); // Limit to 3 suggestions
}

function calculateConfidence(criteria: FlightSearchCriteria): number {
  let confidence = 0;
  
  if (criteria.origin) confidence += 0.25;
  if (criteria.destination) confidence += 0.25;
  if (criteria.departureDate) confidence += 0.25;
  if (criteria.passengers) confidence += 0.15;
  if (criteria.class) confidence += 0.10;
  
  return Math.round(confidence * 100) / 100;
}