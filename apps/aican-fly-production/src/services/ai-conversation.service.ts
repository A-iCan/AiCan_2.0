// LANE 3 (DevAge): AI Conversational Interface with Claude Opus 4.1
// SOLID Principle: Single Responsibility & Dependency Inversion

import Anthropic from '@anthropic-ai/sdk';
import { 
  IAIConversationService, 
  ILoggingService, 
  ICacheService, 
  IConfigService,
  IFlightSearchService,
  IValidationService 
} from './interfaces';
import { 
  IAIConversationContext, 
  IAIResponse, 
  IFlightSearchRequest,
  IFlightOffer 
} from '@/types/flight.types';

export class ClaudeConversationService implements IAIConversationService {
  private anthropic: Anthropic;
  private readonly systemPrompt: string;

  constructor(
    private readonly logging: ILoggingService,
    private readonly cache: ICacheService,
    private readonly config: IConfigService,
    private readonly flightSearch: IFlightSearchService,
    private readonly validation: IValidationService
  ) {
    // Initialize Claude Opus 4.1 with production API key
    this.anthropic = new Anthropic({
      apiKey: config.getRequired<string>('ANTHROPIC_API_KEY'),
    });

    this.systemPrompt = this.buildSystemPrompt();
  }

  async processMessage(context: IAIConversationContext, message: string): Promise<IAIResponse> {
    try {
      await this.logging.logInfo('Processing AI conversation message', {
        sessionId: context.sessionId,
        currentStep: context.currentStep,
        messageLength: message.length
      });

      // Add user message to context
      context.conversationHistory.push({
        role: 'user',
        content: message,
        timestamp: new Date().toISOString()
      });

      // Build conversation messages for Claude
      const messages = this.buildClaudeMessages(context);

      // Call Claude Opus 4.1 API
      const response = await this.anthropic.messages.create({
        model: 'claude-3-opus-20240229', // Using Claude Opus (latest available)
        max_tokens: 2000,
        temperature: 0.3, // Lower temperature for more consistent responses
        system: this.systemPrompt,
        messages: messages
      });

      const assistantMessage = response.content[0].text;

      // Parse AI response and extract structured data
      const aiResponse = await this.parseAIResponse(assistantMessage, context);

      // Add assistant response to context
      context.conversationHistory.push({
        role: 'assistant',
        content: assistantMessage,
        timestamp: new Date().toISOString()
      });

      // Update context with any extracted data
      await this.updateContextFromResponse(context, aiResponse);

      // Cache updated context
      await this.cache.set(`conversation:${context.sessionId}`, context, 3600); // 1 hour TTL

      await this.logging.logMetric('ai_conversation_success', 1, {
        sessionId: context.sessionId,
        action: aiResponse.action || 'none',
        step: context.currentStep
      });

      return aiResponse;

    } catch (error) {
      await this.logging.logError(error as Error, {
        sessionId: context.sessionId,
        service: 'claude-conversation'
      });

      return {
        message: "I apologize, but I'm experiencing some technical difficulties. Please try again or contact our support team.",
        action: undefined,
        nextStep: context.currentStep
      };
    }
  }

  async updateContext(context: IAIConversationContext): Promise<void> {
    try {
      await this.cache.set(`conversation:${context.sessionId}`, context, 3600);
      await this.logging.logInfo('Conversation context updated', {
        sessionId: context.sessionId,
        currentStep: context.currentStep
      });
    } catch (error) {
      await this.logging.logError(error as Error, {
        sessionId: context.sessionId,
        operation: 'update_context'
      });
    }
  }

  async getContext(sessionId: string): Promise<IAIConversationContext | null> {
    try {
      const context = await this.cache.get<IAIConversationContext>(`conversation:${sessionId}`);
      return context;
    } catch (error) {
      await this.logging.logError(error as Error, {
        sessionId,
        operation: 'get_context'
      });
      return null;
    }
  }

  async createSession(userId?: string): Promise<string> {
    const sessionId = `session_${Date.now()}_${Math.random().toString(36).substring(2)}`;
    
    const context: IAIConversationContext = {
      sessionId,
      userId,
      currentStep: 'search',
      conversationHistory: []
    };

    await this.cache.set(`conversation:${sessionId}`, context, 3600);
    
    await this.logging.logInfo('New conversation session created', {
      sessionId,
      userId
    });

    return sessionId;
  }

  private buildSystemPrompt(): string {
    return `You are AiCan Fly's intelligent flight booking assistant. You help users search for flights, make bookings, and manage their travel plans with a friendly, professional, and efficient approach.

Your capabilities:
- Search for flights using real-time data from multiple airlines
- Help users compare prices, schedules, and amenities
- Assist with booking flights and collecting traveler information
- Process payments securely through our system
- Provide travel recommendations and tips

Guidelines:
1. Always be helpful, professional, and concise
2. Ask clarifying questions when needed to provide better service
3. Explain flight options clearly, highlighting key differences
4. Guide users step-by-step through the booking process
5. Prioritize user safety and security in all interactions
6. If you encounter technical issues, gracefully direct users to human support

Current conversation flow:
- search: Help find flights based on user preferences
- selection: Assist with choosing from available options
- booking: Collect traveler details and preferences
- payment: Guide through secure payment process
- confirmation: Provide booking details and next steps

Respond in a conversational, helpful manner and always indicate what the next step should be.`;
  }

  private buildClaudeMessages(context: IAIConversationContext): any[] {
    const messages = [];

    // Add conversation history
    for (const msg of context.conversationHistory) {
      messages.push({
        role: msg.role,
        content: msg.content
      });
    }

    return messages;
  }

  private async parseAIResponse(message: string, context: IAIConversationContext): Promise<IAIResponse> {
    try {
      // Try to extract structured action from the response
      let action: string | undefined;
      let data: any = undefined;
      let nextStep = context.currentStep;

      // Look for action indicators in the message
      if (message.toLowerCase().includes('search for flights') || message.toLowerCase().includes('find flights')) {
        action = 'search_flights';
        data = await this.extractFlightSearchCriteria(message, context);
        nextStep = 'selection';
      } else if (message.toLowerCase().includes('select') && message.toLowerCase().includes('flight')) {
        action = 'select_flight';
        nextStep = 'booking';
      } else if (message.toLowerCase().includes('book') || message.toLowerCase().includes('reservation')) {
        action = 'collect_details';
        nextStep = 'payment';
      } else if (message.toLowerCase().includes('payment') || message.toLowerCase().includes('pay')) {
        action = 'process_payment';
        nextStep = 'confirmation';
      }

      return {
        message,
        action,
        data,
        nextStep
      };

    } catch (error) {
      await this.logging.logError(error as Error, {
        operation: 'parse_ai_response',
        sessionId: context.sessionId
      });

      return {
        message,
        action: undefined,
        nextStep: context.currentStep
      };
    }
  }

  private async extractFlightSearchCriteria(message: string, context: IAIConversationContext): Promise<IFlightSearchRequest | undefined> {
    try {
      // Use Claude to extract structured flight search data
      const extractionResponse = await this.anthropic.messages.create({
        model: 'claude-3-opus-20240229',
        max_tokens: 1000,
        temperature: 0.1,
        system: `Extract flight search criteria from the user message and conversation history. Return a JSON object with:
        {
          "origin": "IATA code or city name",
          "destination": "IATA code or city name", 
          "departureDate": "YYYY-MM-DD",
          "returnDate": "YYYY-MM-DD or null for one-way",
          "passengers": number,
          "class": "economy|business|first",
          "currency": "USD"
        }
        
        Return only valid JSON, no other text.`,
        messages: [
          {
            role: 'user',
            content: `Extract flight search criteria from this conversation:
            
            Recent message: ${message}
            
            Context: ${JSON.stringify(context.conversationHistory.slice(-5))}`
          }
        ]
      });

      const extractedText = extractionResponse.content[0].text.trim();
      
      try {
        const searchRequest = JSON.parse(extractedText) as IFlightSearchRequest;
        
        // Validate the extracted data
        const validation = await this.validation.validateFlightSearch(searchRequest);
        if (validation.isValid) {
          return searchRequest;
        }
      } catch (parseError) {
        await this.logging.logWarning('Failed to parse extracted flight criteria', {
          extractedText,
          sessionId: context.sessionId
        });
      }

    } catch (error) {
      await this.logging.logError(error as Error, {
        operation: 'extract_flight_criteria',
        sessionId: context.sessionId
      });
    }

    return undefined;
  }

  private async updateContextFromResponse(context: IAIConversationContext, response: IAIResponse): Promise<void> {
    if (response.nextStep) {
      context.currentStep = response.nextStep as any;
    }

    if (response.action === 'search_flights' && response.data) {
      context.searchCriteria = response.data as IFlightSearchRequest;
    }

    if (response.action === 'select_flight' && response.data) {
      context.selectedFlight = response.data as IFlightOffer;
    }
  }
}

// Enhanced conversation service with S² lane integration
export class S2EnhancedConversationService implements IAIConversationService {
  constructor(
    private readonly baseService: IAIConversationService,
    private readonly logging: ILoggingService
  ) {}

  async processMessage(context: IAIConversationContext, message: string): Promise<IAIResponse> {
    const startTime = Date.now();
    
    try {
      const response = await this.baseService.processMessage(context, message);
      
      const processingTime = Date.now() - startTime;
      await this.logging.logMetric('s2_conversation_processing_time', processingTime, {
        sessionId: context.sessionId,
        action: response.action || 'none'
      });

      return response;

    } catch (error) {
      await this.logging.logError(error as Error, {
        sessionId: context.sessionId,
        service: 's2_enhanced_conversation'
      });
      throw error;
    }
  }

  async updateContext(context: IAIConversationContext): Promise<void> {
    return this.baseService.updateContext(context);
  }

  async getContext(sessionId: string): Promise<IAIConversationContext | null> {
    return this.baseService.getContext(sessionId);
  }

  async createSession(userId?: string): Promise<string> {
    return this.baseService.createSession(userId);
  }
}

// Factory for creating AI conversation services
export class AIConversationServiceFactory {
  static create(
    provider: 'claude',
    logging: ILoggingService,
    cache: ICacheService,
    config: IConfigService,
    flightSearch: IFlightSearchService,
    validation: IValidationService,
    enableS2Enhancement = true
  ): IAIConversationService {
    let service: IAIConversationService;

    switch (provider) {
      case 'claude':
        service = new ClaudeConversationService(logging, cache, config, flightSearch, validation);
        break;
      default:
        throw new Error(`Unknown AI conversation provider: ${provider}`);
    }

    if (enableS2Enhancement) {
      service = new S2EnhancedConversationService(service, logging);
    }

    return service;
  }
}