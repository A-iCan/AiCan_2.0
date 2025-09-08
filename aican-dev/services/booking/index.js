const express = require('express');
const app = express();
const port = 3005;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'booking',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/bookings', async (req, res) => {
  const { flightId, passengerInfo, paymentInfo } = req.body;

  // Mock booking creation
  const bookingId = `BK${Date.now()}`;

  res.json({
    bookingId,
    status: 'confirmed',
    flightId,
    confirmationCode: `AC${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
    createdAt: new Date().toISOString()
  });
});

app.listen(port, () => {
  console.log(`✈️  Booking Service running on port ${port}`);
});
