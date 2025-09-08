class FlightController {
  constructor() {
    this.searchService = require('../services/FlightSearchService');
  }

  async searchFlights(req, res) {
    try {
      const { from, to, date, mode, arriveBy, departAfter } = req.body;

      const searchParams = {
        from,
        to,
        date,
        mode,
        ...(mode === 'arrival' && { arriveBy }),
        ...(mode === 'departure' && { departAfter })
      };

      const flights = await this.searchService.search(searchParams);

      res.json({
        success: true,
        flights,
        searchParams,
        timestamp: new Date().toISOString()
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: error.message,
        timestamp: new Date().toISOString()
      });
    }
  }
}

module.exports = FlightController;
