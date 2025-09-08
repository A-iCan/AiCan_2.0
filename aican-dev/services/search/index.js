const express = require('express');
const app = express();
const port = 3004;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'search',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/flights/search', async (req, res) => {
  const { mode, from, to, departureDate, arrivalDate } = req.body;

  // Mock flight search results
  const flights = [
    {
      id: 'FL001',
      airline: 'American Airlines',
      flight: 'AA 1234',
      departure: { airport: from, time: '08:00', date: departureDate },
      arrival: { airport: to, time: '11:30', date: departureDate },
      price: 350,
      duration: '3h 30m'
    },
    {
      id: 'FL002',
      airline: 'Delta',
      flight: 'DL 5678',
      departure: { airport: from, time: '14:15', date: departureDate },
      arrival: { airport: to, time: '17:45', date: departureDate },
      price: 425,
      duration: '3h 30m'
    }
  ];

  res.json({
    searchMode: mode,
    results: flights,
    totalResults: flights.length,
    searchTime: '0.15s'
  });
});

app.listen(port, () => {
  console.log(`🔍 Search Service running on port ${port}`);
});
