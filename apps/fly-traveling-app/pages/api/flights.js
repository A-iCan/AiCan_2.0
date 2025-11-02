// Advanced AiCan Fly Flight Search with Arrival-Time Optimization
export default function handler(req, res) {
  const { 
    from = 'SFO', 
    to = 'JFK', 
    arrive_by, 
    depart_after,
    max_price,
    airlines,
    stops,
    sort_by = 'arrival_time'
  } = req.query

  // Enhanced flight database with realistic data
  const allFlights = [
    // Morning departures
    {
      id: 'AA101',
      airline: 'American Airlines',
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T06:00:00-07:00',
      arrival: '2025-09-10T14:30:00-04:00',
      price: 425,
      duration: '5h 30m',
      aircraft: 'Boeing 737-800',
      stops: 0,
      amenities: ['WiFi', 'Power Outlets', 'Entertainment'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 95 // Perfect for business meetings
    },
    {
      id: 'UA205',
      airline: 'United Airlines', 
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T07:30:00-07:00',
      arrival: '2025-09-10T16:15:00-04:00',
      price: 389,
      duration: '5h 45m',
      aircraft: 'Airbus A320',
      stops: 0,
      amenities: ['WiFi', 'Snacks', 'Entertainment'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 88
    },
    {
      id: 'DL315',
      airline: 'Delta Airlines',
      from: from.toUpperCase(),
      to: to.toUpperCase(), 
      departure: '2025-09-10T09:15:00-07:00',
      arrival: '2025-09-10T17:45:00-04:00',
      price: 445,
      duration: '5h 30m',
      aircraft: 'Boeing 757-200',
      stops: 0,
      amenities: ['WiFi', 'Power Outlets', 'Premium Snacks', 'Entertainment'],
      cabin_class: 'Economy Plus',
      baggage: 'Carry-on + Checked bag',
      arrival_score: 92
    },
    // Afternoon departures
    {
      id: 'B6422',
      airline: 'JetBlue Airways',
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T12:30:00-07:00',
      arrival: '2025-09-10T21:00:00-04:00',
      price: 299,
      duration: '5h 30m',
      aircraft: 'Airbus A321',
      stops: 0,
      amenities: ['WiFi', 'Live TV', 'Free Snacks', 'Extra Legroom'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 75 // Good for leisure
    },
    {
      id: 'AS678',
      airline: 'Alaska Airlines',
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T14:45:00-07:00',
      arrival: '2025-09-10T23:30:00-04:00',
      price: 365,
      duration: '5h 45m',
      aircraft: 'Boeing 737 MAX 9',
      stops: 0,
      amenities: ['WiFi', 'Power Outlets', 'Premium Snacks'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 65
    },
    // Evening departures
    {
      id: 'UA847',
      airline: 'United Airlines',
      from: from.toUpperCase(), 
      to: to.toUpperCase(),
      departure: '2025-09-10T18:20:00-07:00',
      arrival: '2025-09-11T02:45:00-04:00',
      price: 335,
      duration: '5h 25m',
      aircraft: 'Boeing 787-9',
      stops: 0,
      amenities: ['WiFi', 'Power Outlets', 'Premium Entertainment', 'Meal Service'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 45 // Late arrival
    },
    // Connecting flights (lower prices, longer duration)
    {
      id: 'AA1205',
      airline: 'American Airlines',
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T10:30:00-07:00',
      arrival: '2025-09-10T20:15:00-04:00',
      price: 275,
      duration: '6h 45m',
      aircraft: 'Boeing 737-800',
      stops: 1,
      connection_city: 'DFW',
      amenities: ['WiFi', 'Entertainment'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 70
    },
    {
      id: 'DL2891',
      airline: 'Delta Airlines',
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure: '2025-09-10T08:00:00-07:00', 
      arrival: '2025-09-10T18:30:00-04:00',
      price: 245,
      duration: '7h 30m',
      aircraft: 'Airbus A220',
      stops: 1,
      connection_city: 'ATL',
      amenities: ['WiFi', 'Snacks', 'Entertainment'],
      cabin_class: 'Economy',
      baggage: 'Carry-on included',
      arrival_score: 85
    }
  ]

  let flights = [...allFlights]

  // Apply filters
  if (arrive_by) {
    const targetArrival = new Date(arrive_by)
    flights = flights.filter(flight => {
      const flightArrival = new Date(flight.arrival)
      return flightArrival <= targetArrival
    })
  }

  if (depart_after) {
    const earliestDeparture = new Date(depart_after)
    flights = flights.filter(flight => {
      const flightDeparture = new Date(flight.departure)
      return flightDeparture >= earliestDeparture
    })
  }

  if (max_price) {
    flights = flights.filter(flight => flight.price <= parseInt(max_price))
  }

  if (airlines) {
    const airlineList = airlines.split(',').map(a => a.trim())
    flights = flights.filter(flight => 
      airlineList.some(airline => 
        flight.airline.toLowerCase().includes(airline.toLowerCase())
      )
    )
  }

  if (stops) {
    const maxStops = parseInt(stops)
    flights = flights.filter(flight => flight.stops <= maxStops)
  }

  // Advanced sorting with arrival-time optimization
  switch (sort_by) {
    case 'arrival_time':
      if (arrive_by) {
        // Optimize for target arrival time
        const target = new Date(arrive_by)
        flights.sort((a, b) => {
          const aDiff = Math.abs(target - new Date(a.arrival))
          const bDiff = Math.abs(target - new Date(b.arrival))
          return aDiff - bDiff
        })
      } else {
        flights.sort((a, b) => new Date(a.arrival) - new Date(b.arrival))
      }
      break
    case 'price':
      flights.sort((a, b) => a.price - b.price)
      break
    case 'duration':
      flights.sort((a, b) => {
        const aDuration = parseInt(a.duration.split('h')[0]) * 60 + parseInt(a.duration.split('h')[1])
        const bDuration = parseInt(b.duration.split('h')[0]) * 60 + parseInt(b.duration.split('h')[1])
        return aDuration - bDuration
      })
      break
    case 'arrival_score':
      flights.sort((a, b) => b.arrival_score - a.arrival_score)
      break
    default:
      // Default: Smart sorting combining price, arrival score, and duration
      flights.sort((a, b) => {
        const aScore = a.arrival_score * 0.4 + (500 - a.price) * 0.1 + (100 - a.stops * 30) * 0.5
        const bScore = b.arrival_score * 0.4 + (500 - b.price) * 0.1 + (100 - b.stops * 30) * 0.5
        return bScore - aScore
      })
  }

  // Generate recommendations
  const recommendations = []
  if (flights.length > 0) {
    const bestFlight = flights[0]
    recommendations.push({
      type: 'best_overall',
      flight: bestFlight,
      reason: `Highest arrival score (${bestFlight.arrival_score}/100) with optimal timing for your destination`
    })

    const cheapest = flights.reduce((min, flight) => flight.price < min.price ? flight : min, flights[0])
    if (cheapest.id !== bestFlight.id) {
      recommendations.push({
        type: 'best_value',
        flight: cheapest,
        reason: `Lowest price at $${cheapest.price} - save $${bestFlight.price - cheapest.price}`
      })
    }

    const fastest = flights.reduce((min, flight) => {
      const minDuration = parseInt(min.duration.split('h')[0]) * 60 + parseInt(min.duration.split('h')[1])
      const flightDuration = parseInt(flight.duration.split('h')[0]) * 60 + parseInt(flight.duration.split('h')[1])
      return flightDuration < minDuration ? flight : min
    }, flights[0])
    
    if (fastest.id !== bestFlight.id && fastest.id !== cheapest.id) {
      recommendations.push({
        type: 'fastest',
        flight: fastest,
        reason: `Shortest flight time: ${fastest.duration} with ${fastest.stops} stops`
      })
    }
  }

  // Calculate statistics
  const stats = {
    total_results: flights.length,
    price_range: flights.length > 0 ? {
      min: Math.min(...flights.map(f => f.price)),
      max: Math.max(...flights.map(f => f.price)),
      average: Math.round(flights.reduce((sum, f) => sum + f.price, 0) / flights.length)
    } : null,
    airlines_available: [...new Set(flights.map(f => f.airline))],
    direct_flights: flights.filter(f => f.stops === 0).length,
    connecting_flights: flights.filter(f => f.stops > 0).length
  }

  // Response with comprehensive flight data
  res.status(200).json({
    search_params: {
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      arrive_by,
      depart_after,
      max_price: max_price ? parseInt(max_price) : null,
      airlines: airlines || null,
      max_stops: stops ? parseInt(stops) : null,
      sort_by
    },
    flights,
    recommendations,
    statistics: stats,
    meta: {
      search_time: new Date().toISOString(),
      results_count: flights.length,
      optimization: arrive_by ? 'arrival_time_optimized' : 'standard_search',
      api_version: '2.0',
      features: [
        'arrival_time_optimization',
        'smart_sorting',
        'price_filtering', 
        'airline_filtering',
        'stop_filtering',
        'comprehensive_flight_data'
      ]
    }
  })
}