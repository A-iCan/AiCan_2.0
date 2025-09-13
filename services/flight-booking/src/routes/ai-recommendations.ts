import { Router, Request, Response } from 'express';
import { aiRecommendationsService } from '../services/ai-recommendations.service';
import { flightSearchService } from '../services/flight-search.service';
import { authMiddleware } from '../middleware/auth';
import { logger } from '../utils/logger';

const router = Router();

// Get AI-powered flight recommendations
router.post('/recommendations', authMiddleware, async (req: Request, res: Response) => {
  try {
    const { searchParams, userPreferences } = req.body;

    // Search for flights
    const flights = await flightSearchService.searchFlights(searchParams);

    // Get AI recommendations
    const recommendations = await aiRecommendationsService.getPersonalizedRecommendations(
      flights,
      userPreferences,
      req.user?.searchHistory
    );

    res.json({
      success: true,
      recommendations: recommendations.slice(0, 10),
      totalFlights: flights.length,
      aiPowered: true
    });
  } catch (error) {
    logger.error('Recommendation endpoint error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to generate recommendations'
    });
  }
});

// Predict price drops for a specific flight
router.get('/predict-price/:flightId', authMiddleware, async (req: Request, res: Response) => {
  try {
    const { flightId } = req.params;

    const flight = await flightSearchService.getFlightDetails(flightId);
    if (!flight) {
      return res.status(404).json({
        success: false,
        error: 'Flight not found'
      });
    }

    const prediction = await aiRecommendationsService.predictPriceDrops(flight);

    res.json({
      success: true,
      flightId,
      currentPrice: flight.price,
      prediction
    });
  } catch (error) {
    logger.error('Price prediction error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to predict price changes'
    });
  }
});

// Get alternative route suggestions
router.post('/alternative-routes', authMiddleware, async (req: Request, res: Response) => {
  try {
    const { origin, destination } = req.body;

    const alternatives = await aiRecommendationsService.suggestAlternativeRoutes(
      origin,
      destination
    );

    res.json({
      success: true,
      alternatives
    });
  } catch (error) {
    logger.error('Alternative routes error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to suggest alternative routes'
    });
  }
});

export { router as aiRecommendationsRouter };