import { VertexAI } from '@google-cloud/vertexai';
import { logger } from '../utils/logger';
import { Flight } from './flight-search.service';
import { redisClient } from '../cache/redis';

// Initialize Vertex AI with Gemini 2.5 Pro
const vertexAI = new VertexAI({
  project: process.env.GOOGLE_CLOUD_PROJECT!,
  location: process.env.GOOGLE_CLOUD_REGION || 'us-central1',
});

const model = vertexAI.preview.getGenerativeModel({
  model: 'gemini-2.5-pro-latest',
  generationConfig: {
    maxOutputTokens: 2048,
    temperature: 0.7,
    topP: 0.8,
    topK: 40,
  },
});

export interface UserPreferences {
  budget: number;
  preferredAirlines?: string[];
  seatPreference?: 'window' | 'aisle' | 'middle';
  mealPreference?: string;
  travelPurpose?: 'business' | 'leisure' | 'family';
  flexibleDates?: boolean;
  loyaltyPrograms?: string[];
}

export interface FlightRecommendation {
  flight: Flight;
  score: number;
  reasons: string[];
  aiInsights: string;
  alternativeDates?: { date: string; priceDiff: number }[];
  upgradeSuggestion?: { class: string; additionalCost: number };
}

export class AIRecommendationsService {
  async getPersonalizedRecommendations(
    flights: Flight[],
    userPreferences: UserPreferences,
    searchHistory?: any[]
  ): Promise<FlightRecommendation[]> {
    const cacheKey = `ai-rec:${JSON.stringify({ flights: flights.slice(0, 3), prefs: userPreferences })}`;

    // Check cache
    const cached = await redisClient.get(cacheKey);
    if (cached) {
      return JSON.parse(cached);
    }

    try {
      // Prepare context for AI
      const prompt = this.buildRecommendationPrompt(flights, userPreferences, searchHistory);

      // Get AI recommendations
      const result = await model.generateContent(prompt);
      const response = await result.response;
      const aiAnalysis = response.text();

      // Parse and score flights
      const recommendations = this.scoreAndRankFlights(flights, userPreferences, aiAnalysis);

      // Cache for 15 minutes
      await redisClient.setex(cacheKey, 900, JSON.stringify(recommendations));

      logger.info(`Generated ${recommendations.length} AI-powered recommendations`);
      return recommendations;
    } catch (error) {
      logger.error('AI recommendation generation failed:', error);
      // Fallback to basic scoring
      return this.basicScoring(flights, userPreferences);
    }
  }

  async predictPriceDrops(flight: Flight): Promise<{ likelihood: number; estimatedDrop: number; bestBookingTime: string }> {
    try {
      const prompt = `
        Analyze flight pricing patterns:
        Flight: ${flight.airline} ${flight.flightNumber}
        Route: ${flight.origin} to ${flight.destination}
        Current Price: ${flight.currency} ${flight.price}
        Departure: ${flight.departureTime}

        Based on historical patterns and current market conditions, predict:
        1. Likelihood of price drop (0-100%)
        2. Estimated price drop amount
        3. Best time to book (days before departure)

        Format response as JSON.
      `;

      const result = await model.generateContent(prompt);
      const response = await result.response;
      const prediction = JSON.parse(response.text());

      return {
        likelihood: prediction.likelihood || 0,
        estimatedDrop: prediction.estimatedDrop || 0,
        bestBookingTime: prediction.bestBookingTime || '7-14 days before'
      };
    } catch (error) {
      logger.error('Price prediction failed:', error);
      return { likelihood: 0, estimatedDrop: 0, bestBookingTime: 'Now' };
    }
  }

  async suggestAlternativeRoutes(origin: string, destination: string): Promise<any[]> {
    try {
      const prompt = `
        Suggest alternative flight routes from ${origin} to ${destination} that might be:
        1. More cost-effective (with layovers)
        2. Using nearby airports
        3. Split into separate bookings
        4. Using alternative dates

        Provide top 3 alternatives with estimated savings.
      `;

      const result = await model.generateContent(prompt);
      const response = await result.response;
      return this.parseAlternativeRoutes(response.text());
    } catch (error) {
      logger.error('Alternative route suggestion failed:', error);
      return [];
    }
  }

  private buildRecommendationPrompt(
    flights: Flight[],
    preferences: UserPreferences,
    history?: any[]
  ): string {
    return `
      As an AI travel assistant, analyze these flights and provide personalized recommendations:

      User Preferences:
      - Budget: ${preferences.budget}
      - Travel Purpose: ${preferences.travelPurpose || 'not specified'}
      - Preferred Airlines: ${preferences.preferredAirlines?.join(', ') || 'none'}
      - Flexible Dates: ${preferences.flexibleDates ? 'Yes' : 'No'}

      Available Flights (JSON):
      ${JSON.stringify(flights.slice(0, 10), null, 2)}

      ${history ? `Previous Searches: ${JSON.stringify(history.slice(-3))}` : ''}

      Provide:
      1. Top 3 flight recommendations with detailed reasons
      2. Price optimization suggestions
      3. Comfort vs cost trade-offs
      4. Alternative date suggestions if flexible
      5. Upgrade recommendations if within 20% of budget

      Format as structured analysis for each recommended flight.
    `;
  }

  private scoreAndRankFlights(
    flights: Flight[],
    preferences: UserPreferences,
    aiAnalysis: string
  ): FlightRecommendation[] {
    return flights.map(flight => {
      let score = 100;
      const reasons: string[] = [];

      // Price scoring
      const priceRatio = flight.price / preferences.budget;
      if (priceRatio <= 0.7) {
        score += 20;
        reasons.push('Excellent value - well under budget');
      } else if (priceRatio <= 1.0) {
        score += 10;
        reasons.push('Within budget');
      } else {
        score -= 20;
      }

      // Airline preference
      if (preferences.preferredAirlines?.includes(flight.airline)) {
        score += 15;
        reasons.push(`Preferred airline: ${flight.airline}`);
      }

      // Non-stop preference for business travel
      if (preferences.travelPurpose === 'business' && flight.stops === 0) {
        score += 25;
        reasons.push('Non-stop flight - ideal for business');
      }

      // Travel class optimization
      if (flight.travelClass === 'BUSINESS' && preferences.travelPurpose === 'business') {
        score += 15;
        reasons.push('Business class available');
      }

      return {
        flight,
        score,
        reasons,
        aiInsights: this.extractFlightInsights(flight, aiAnalysis),
        alternativeDates: this.suggestAlternativeDates(flight),
        upgradeSuggestion: this.suggestUpgrade(flight, preferences.budget)
      };
    }).sort((a, b) => b.score - a.score);
  }

  private extractFlightInsights(flight: Flight, aiAnalysis: string): string {
    // Extract relevant insights from AI analysis
    const flightSection = aiAnalysis.includes(flight.flightNumber)
      ? aiAnalysis.substring(
          aiAnalysis.indexOf(flight.flightNumber),
          aiAnalysis.indexOf(flight.flightNumber) + 200
        )
      : `Good ${flight.stops === 0 ? 'non-stop' : 'connecting'} option with ${flight.airline}`;

    return flightSection;
  }

  private suggestAlternativeDates(flight: Flight): { date: string; priceDiff: number }[] {
    // Simulate alternative date suggestions
    const baseDate = new Date(flight.departureTime);
    return [
      {
        date: new Date(baseDate.getTime() - 86400000).toISOString().split('T')[0],
        priceDiff: -50 + Math.random() * 30
      },
      {
        date: new Date(baseDate.getTime() + 86400000).toISOString().split('T')[0],
        priceDiff: -30 + Math.random() * 20
      }
    ];
  }

  private suggestUpgrade(flight: Flight, budget: number): { class: string; additionalCost: number } | undefined {
    if (flight.travelClass === 'ECONOMY' && flight.price * 1.5 <= budget) {
      return {
        class: 'PREMIUM_ECONOMY',
        additionalCost: flight.price * 0.5
      };
    }
    return undefined;
  }

  private basicScoring(flights: Flight[], preferences: UserPreferences): FlightRecommendation[] {
    // Fallback scoring without AI
    return this.scoreAndRankFlights(flights, preferences, '');
  }

  private parseAlternativeRoutes(aiResponse: string): any[] {
    try {
      // Parse AI response for alternative routes
      return JSON.parse(aiResponse);
    } catch {
      return [];
    }
  }
}

export const aiRecommendationsService = new AIRecommendationsService();