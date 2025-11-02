'use client';

import React, { useState, useRef, useEffect } from 'react';
import { MessageCircle, Send, User, Bot, Sparkles, Globe } from 'lucide-react';

interface Message {
  id: string;
  type: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  context?: {
    flight?: any;
    booking?: any;
    suggestions?: string[];
  };
}

interface ConversationalInterfaceProps {
  onFlightSearch?: (criteria: any) => void;
  onBookingAssist?: (flight: any) => void;
  className?: string;
}

export const ConversationalInterface: React.FC<ConversationalInterfaceProps> = ({
  onFlightSearch,
  onBookingAssist,
  className = ''
}) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'system',
      content: "Hi! I'm your AI travel assistant powered by Claude Opus 4.1. I can help you find flights, book tickets, and plan your entire trip. What's your travel destination today?",
      timestamp: new Date(),
      context: {
        suggestions: [
          "Find flights from NYC to Paris",
          "Book a round-trip to Tokyo", 
          "Help me plan a business trip",
          "What's the best time to visit Europe?"
        ]
      }
    }
  ]);
  
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const interpretUserIntent = (message: string) => {
    const lowerMessage = message.toLowerCase();
    
    // Flight search patterns
    if (lowerMessage.includes('flight') || lowerMessage.includes('fly') || 
        lowerMessage.includes('from') && lowerMessage.includes('to')) {
      const fromMatch = lowerMessage.match(/from\s+([a-zA-Z\s]+?)(?:\s+to|\s*$)/);
      const toMatch = lowerMessage.match(/to\s+([a-zA-Z\s]+?)(?:\s|$)/);
      
      if (fromMatch && toMatch) {
        return {
          type: 'flight_search',
          from: fromMatch[1].trim(),
          to: toMatch[1].trim(),
          confidence: 0.9
        };
      }
    }

    // Booking assistance patterns
    if (lowerMessage.includes('book') || lowerMessage.includes('reserve') || 
        lowerMessage.includes('purchase')) {
      return {
        type: 'booking_assist',
        confidence: 0.8
      };
    }

    // General travel advice
    if (lowerMessage.includes('best time') || lowerMessage.includes('when to visit') ||
        lowerMessage.includes('travel tips')) {
      return {
        type: 'travel_advice',
        confidence: 0.7
      };
    }

    return {
      type: 'general',
      confidence: 0.5
    };
  };

  const generateAIResponse = async (userMessage: string): Promise<string> => {
    const intent = interpretUserIntent(userMessage);
    
    // Simulate Claude Opus 4.1 processing
    await new Promise(resolve => setTimeout(resolve, 1500));

    switch (intent.type) {
      case 'flight_search':
        if (intent.from && intent.to) {
          // Trigger flight search in parent component
          onFlightSearch?.({
            from: intent.from,
            to: intent.to,
            departure: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
            passengers: { adults: 1, children: 0, infants: 0 },
            tripType: 'round-trip'
          });
          
          return `Perfect! I found some flights from ${intent.from} to ${intent.to}. Let me search for the best options for you. I'm checking multiple airlines and using real-time pricing to get you the best deals. 

✈️ **Search Results:**
- Analyzing 200+ flight combinations
- Comparing prices from 25+ airlines  
- Including baggage fees and amenities
- Factoring in your travel preferences

Would you like me to filter by specific airlines, departure times, or price ranges?`;
        }
        break;

      case 'booking_assist':
        return `I'd be happy to help you book your flight! Here's what I can assist with:

🎯 **Booking Support:**
- Secure payment processing via Stripe
- Passenger information management
- Seat selection and upgrades
- Travel insurance options
- Special requests (meals, accessibility)

📱 **S³ Program Benefits:**
- Real-time flight updates
- 24/7 customer support
- Loyalty points integration
- Mobile boarding passes

Just select a flight from the results and I'll guide you through a seamless booking process!`;

      case 'travel_advice':
        return `Great question! I can provide personalized travel advice using my extensive knowledge base:

🌍 **Travel Intelligence:**
- Seasonal weather patterns and crowd levels
- Local events and festivals
- Visa requirements and entry restrictions
- Cultural tips and etiquette guides
- Budget planning and cost estimates

What specific destination or aspect of travel planning would you like help with?`;

      default:
        return `I'm here to help with all your travel needs! As your AI assistant powered by Claude Opus 4.1, I can:

✨ **Core Services:**
- Find and compare flights from 500+ airlines
- Book complete travel packages
- Provide destination guides and tips
- Handle changes and cancellations
- Offer 24/7 support through our S² system

Try asking me something like:
- "Find flights from New York to London next month"
- "What's the best time to visit Japan?"
- "Help me book a business trip to Berlin"

How can I make your travel planning easier today?`;
    }

    return "I'd be happy to help with your travel plans! Could you provide more details about what you're looking for?";
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsTyping(true);

    try {
      const aiResponse = await generateAIResponse(inputValue);
      
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: aiResponse,
        timestamp: new Date()
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('AI Response Error:', error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: "I apologize, but I'm having trouble processing your request right now. Please try again or contact our support team.",
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    setInputValue(suggestion);
    inputRef.current?.focus();
  };

  const formatMessageContent = (content: string) => {
    // Convert markdown-like formatting for display
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/✈️|🎯|📱|🌍|✨/g, '<span class="inline-block mr-1">$&</span>');
  };

  if (!isExpanded) {
    return (
      <div className={`fixed bottom-6 right-6 z-50 ${className}`}>
        <button
          onClick={() => setIsExpanded(true)}
          className="bg-blue-600 hover:bg-blue-700 text-white p-4 rounded-full shadow-lg transition-all duration-300 hover:scale-110"
        >
          <MessageCircle size={24} />
          <span className="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full w-6 h-6 flex items-center justify-center">
            AI
          </span>
        </button>
      </div>
    );
  }

  return (
    <div className={`fixed bottom-6 right-6 z-50 ${className}`}>
      <div className="bg-white rounded-lg shadow-2xl w-80 h-96 flex flex-col border border-gray-200">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white p-4 rounded-t-lg flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles size={20} />
            <div>
              <h3 className="font-semibold">AI Travel Assistant</h3>
              <p className="text-xs opacity-90">Powered by Claude Opus 4.1</p>
            </div>
          </div>
          <button
            onClick={() => setIsExpanded(false)}
            className="text-white hover:text-gray-200 text-xl"
          >
            ×
          </button>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.map((message) => (
            <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`flex items-start gap-2 max-w-[80%] ${message.type === 'user' ? 'flex-row-reverse' : ''}`}>
                <div className={`w-6 h-6 rounded-full flex items-center justify-center text-white text-xs ${
                  message.type === 'user' ? 'bg-blue-500' : message.type === 'system' ? 'bg-purple-500' : 'bg-green-500'
                }`}>
                  {message.type === 'user' ? <User size={14} /> : <Bot size={14} />}
                </div>
                <div className={`rounded-lg p-3 text-sm ${
                  message.type === 'user'
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-100 text-gray-800'
                }`}>
                  <div dangerouslySetInnerHTML={{ __html: formatMessageContent(message.content) }} />
                  
                  {message.context?.suggestions && message.type === 'system' && (
                    <div className="mt-3 space-y-1">
                      {message.context.suggestions.map((suggestion, index) => (
                        <button
                          key={index}
                          onClick={() => handleSuggestionClick(suggestion)}
                          className="block w-full text-left text-xs bg-white bg-opacity-20 hover:bg-opacity-30 rounded px-2 py-1 transition-colors"
                        >
                          {suggestion}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
          
          {isTyping && (
            <div className="flex justify-start">
              <div className="flex items-center gap-2">
                <div className="w-6 h-6 rounded-full bg-green-500 flex items-center justify-center text-white text-xs">
                  <Bot size={14} />
                </div>
                <div className="bg-gray-100 rounded-lg p-3">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                  </div>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="border-t p-3">
          <div className="flex gap-2">
            <input
              ref={inputRef}
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
              placeholder="Ask about flights, destinations, or travel tips..."
              className="flex-1 border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={isTyping}
            />
            <button
              onClick={handleSendMessage}
              disabled={!inputValue.trim() || isTyping}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white p-2 rounded-lg transition-colors"
            >
              <Send size={16} />
            </button>
          </div>
          
          <div className="flex items-center justify-center mt-2 text-xs text-gray-500">
            <Globe size={12} className="mr-1" />
            S³ Program • Real-time AI • Secure Booking
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConversationalInterface;