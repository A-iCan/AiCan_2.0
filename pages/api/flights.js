// AiCan Fly - Enhanced Flight Search with Departure Date Intelligence
// Specialized FlightSearchAgent Implementation
// Features: Departure date optimization, multi-date search, price trends, roundtrip support

// SOLID Principles Implementation
class IFlightSearchService {
  async searchFlights(params) { throw new Error('Must implement searchFlights') }
  async analyzePriceTrends(params) { throw new Error('Must implement analyzePriceTrends') }
  async getMultiDateOptions(params) { throw new Error('Must implement getMultiDateOptions') }
}

class IDateFlexibilityService {
  getFlexibleDates(baseDate, flexibility) { throw new Error('Must implement getFlexibleDates') }
  comparePricesAcrossDates(flights) { throw new Error('Must implement comparePricesAcrossDates') }
}

class IRoundtripService {
  searchRoundtrip(params) { throw new Error('Must implement searchRoundtrip') }
  optimizeRoundtripPricing(outbound, return_flights) { throw new Error('Must implement optimizeRoundtripPricing') }
}

// Concrete implementations following Single Responsibility Principle
class DateFlexibilityService {
  getFlexibleDates(baseDate, flexibility = 3) {
    const dates = []
    const base = new Date(baseDate)

    for (let i = -flexibility; i <= flexibility; i++) {
      const date = new Date(base)
      date.setDate(base.getDate() + i)
      dates.push(date.toISOString().split('T')[0])
    }

    return dates
  }

  comparePricesAcrossDates(flightsByDate) {
    const comparison = {}
    let lowestPrice = Infinity
    let bestDate = null

    Object.entries(flightsByDate).forEach(([date, flights]) => {
      if (flights.length > 0) {
        const minPrice = Math.min(...flights.map(f => f.price))
        const avgPrice = flights.reduce((sum, f) => sum + f.price, 0) / flights.length

        comparison[date] = {
          min_price: minPrice,
          avg_price: Math.round(avgPrice),
          flight_count: flights.length,
          savings: null // Will be calculated after finding lowest
        }

        if (minPrice < lowestPrice) {
          lowestPrice = minPrice
          bestDate = date
        }
      }
    })

    // Calculate savings compared to lowest price
    Object.keys(comparison).forEach(date => {
      comparison[date].savings = comparison[date].min_price - lowestPrice
    })

    return { comparison, best_date: bestDate, lowest_price: lowestPrice }
  }
}

class PriceTrendAnalyzer {
  analyzeTrends(flightsByDate) {
    const dates = Object.keys(flightsByDate).sort()
    const trends = []

    for (let i = 1; i < dates.length; i++) {
      const prevDate = dates[i - 1]
      const currDate = dates[i]

      const prevFlights = flightsByDate[prevDate] || []
      const currFlights = flightsByDate[currDate] || []

      if (prevFlights.length > 0 && currFlights.length > 0) {
        const prevAvg = prevFlights.reduce((sum, f) => sum + f.price, 0) / prevFlights.length
        const currAvg = currFlights.reduce((sum, f) => sum + f.price, 0) / currFlights.length

        const change = currAvg - prevAvg
        const changePercent = (change / prevAvg) * 100

        trends.push({
          date: currDate,
          price_change: Math.round(change),
          change_percent: Math.round(changePercent * 10) / 10,
          trend: change > 10 ? 'rising' : change < -10 ? 'falling' : 'stable'
        })
      }
    }

    return trends
  }

  getPriceAlerts(trends, threshold = 15) {
    return trends
      .filter(t => Math.abs(t.change_percent) > threshold)
      .map(t => ({
        date: t.date,
        alert_type: t.trend === 'falling' ? 'price_drop' : 'price_spike',
        message: t.trend === 'falling'
          ? `Great news! Prices dropped ${Math.abs(t.change_percent)}% for ${t.date}`
          : `Price alert: Prices increased ${t.change_percent}% for ${t.date}`,
        savings_potential: t.trend === 'falling' ? Math.abs(t.price_change) : 0
      }))
  }
}

class RoundtripFlightService {
  searchRoundtrip(outboundFlights, returnFlights) {
    const combinations = []

    outboundFlights.slice(0, 5).forEach(outbound => { // Limit to top 5 for performance
      returnFlights.slice(0, 5).forEach(returnFlight => {
        const totalPrice = outbound.price + returnFlight.price
        const totalDuration = this.calculateTotalTripDuration(outbound, returnFlight)

        combinations.push({
          id: `${outbound.id}-${returnFlight.id}`,
          outbound,
          return: returnFlight,
          total_price: totalPrice,
          price_breakdown: {
            outbound: outbound.price,
            return: returnFlight.price,
            savings: this.calculateRoundtripSavings(outbound.price, returnFlight.price)
          },
          total_duration: totalDuration,
          trip_rating: this.calculateTripRating(outbound, returnFlight, totalPrice)
        })
      })
    })

    return combinations.sort((a, b) => b.trip_rating - a.trip_rating)
  }

  calculateTotalTripDuration(outbound, returnFlight) {
    const outboundDep = new Date(outbound.departure)
    const returnArr = new Date(returnFlight.arrival)
    const diffHours = (returnArr - outboundDep) / (1000 * 60 * 60)
    return `${Math.floor(diffHours / 24)}d ${Math.floor(diffHours % 24)}h`
  }

  calculateRoundtripSavings(outboundPrice, returnPrice) {
    // Simulate typical roundtrip discounts
    const individualTotal = outboundPrice + returnPrice
    const roundtripDiscount = Math.floor(individualTotal * 0.05) // 5% typical saving
    return roundtripDiscount
  }

  calculateTripRating(outbound, returnFlight, totalPrice) {
    // Combine arrival scores, price efficiency, and convenience
    const avgArrivalScore = (outbound.arrival_score + returnFlight.arrival_score) / 2
    const priceEfficiency = Math.max(0, 100 - (totalPrice - 500) / 10) // Normalize price
    const convenience = outbound.stops === 0 && returnFlight.stops === 0 ? 20 : 0

    return Math.round(avgArrivalScore * 0.5 + priceEfficiency * 0.3 + convenience * 0.2)
  }
}

// Factory pattern for service creation (Dependency Inversion)
class FlightServiceFactory {
  static createDateFlexibilityService() {
    return new DateFlexibilityService()
  }

  static createPriceTrendAnalyzer() {
    return new PriceTrendAnalyzer()
  }

  static createRoundtripService() {
    return new RoundtripFlightService()
  }
}

// Main handler with enhanced departure date functionality
export default function handler(req, res) {
  const {
    from = 'SFO',
    to = 'JFK',
    departure_date,
    departure_flexibility = 0,
    return_date,
    trip_type = 'oneway',
    arrive_by,
    depart_after,
    max_price,
    airlines,
    stops,
    sort_by = 'smart',
    price_alerts = false,
    calendar_view = false,
    multi_date_search = false
  } = req.query

  // Initialize services using Factory pattern
  const dateService = FlightServiceFactory.createDateFlexibilityService()
  const trendAnalyzer = FlightServiceFactory.createPriceTrendAnalyzer()
  const roundtripService = FlightServiceFactory.createRoundtripService()

  // Enhanced flight database with departure date variations
  const baseFlightTemplates = [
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

  // Generate flights for multiple dates if requested
  let allFlights = []

  if (departure_date || multi_date_search) {
    let searchDates = []

    if (departure_date && departure_flexibility > 0) {
      searchDates = dateService.getFlexibleDates(departure_date, parseInt(departure_flexibility))
    } else if (departure_date) {
      searchDates = [departure_date]
    } else if (multi_date_search) {
      // Default to next 7 days for multi-date search
      const today = new Date()
      searchDates = Array.from({ length: 7 }, (_, i) => {
        const date = new Date(today)
        date.setDate(today.getDate() + i)
        return date.toISOString().split('T')[0]
      })
    }

    // Generate flights for each search date
    searchDates.forEach(date => {
      const dateFlights = baseFlightTemplates.map(template => {
        const dateObj = new Date(date)
        const departure = new Date(template.departure)
        const arrival = new Date(template.arrival)

        // Adjust dates while maintaining time
        departure.setFullYear(dateObj.getFullYear(), dateObj.getMonth(), dateObj.getDate())
        arrival.setFullYear(dateObj.getFullYear(), dateObj.getMonth(), dateObj.getDate())

        // Add price variation based on date (weekend vs weekday, etc.)
        const dayOfWeek = dateObj.getDay()
        const isWeekend = dayOfWeek === 0 || dayOfWeek === 6
        const priceMultiplier = isWeekend ? 1.15 : 1.0

        return {
          ...template,
          id: `${template.id}_${date}`,
          departure: departure.toISOString(),
          arrival: arrival.toISOString(),
          price: Math.round(template.price * priceMultiplier),
          search_date: date,
          day_of_week: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][dayOfWeek],
          weekend_pricing: isWeekend
        }
      })
      allFlights.push(...dateFlights)
    })
  } else {
    // Use base templates with default date adjustments for backwards compatibility
    allFlights = baseFlightTemplates.map(template => ({
      ...template,
      search_date: '2025-09-10', // Default date for compatibility
      day_of_week: 'Wed',
      weekend_pricing: false
    }))
  }

  let flights = [...allFlights]

  // Apply filters (backwards compatible)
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

  // Enhanced sorting with departure date intelligence
  switch (sort_by) {
    case 'arrival_time':
      if (arrive_by) {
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
    case 'departure_time':
      flights.sort((a, b) => new Date(a.departure) - new Date(b.departure))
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
    case 'date_flexible':
      // Sort by best price-date combination when using flexible dates
      flights.sort((a, b) => {
        const aScore = a.arrival_score * 0.3 + (600 - a.price) * 0.4 + (!a.weekend_pricing ? 10 : 0) * 0.3
        const bScore = b.arrival_score * 0.3 + (600 - b.price) * 0.4 + (!b.weekend_pricing ? 10 : 0) * 0.3
        return bScore - aScore
      })
      break
    case 'smart':
    default:
      // Enhanced smart sorting including departure date factors
      flights.sort((a, b) => {
        const aScore = a.arrival_score * 0.35 + (600 - a.price) * 0.3 + (100 - a.stops * 25) * 0.25 + (!a.weekend_pricing ? 5 : 0) * 0.1
        const bScore = b.arrival_score * 0.35 + (600 - b.price) * 0.3 + (100 - b.stops * 25) * 0.25 + (!b.weekend_pricing ? 5 : 0) * 0.1
        return bScore - aScore
      })
  }

  // Generate recommendations (enhanced)
  const recommendations = []
  if (flights.length > 0) {
    const bestFlight = flights[0]
    recommendations.push({
      type: 'best_overall',
      flight: bestFlight,
      reason: `Highest overall score combining timing (${bestFlight.arrival_score}/100), price ($${bestFlight.price}), and convenience`
    })

    const cheapest = flights.reduce((min, flight) => flight.price < min.price ? flight : min, flights[0])
    if (cheapest.id !== bestFlight.id) {
      recommendations.push({
        type: 'best_value',
        flight: cheapest,
        reason: `Lowest price at $${cheapest.price} - save $${bestFlight.price - cheapest.price}`
      })
    }

    // Add departure date specific recommendations
    if (departure_flexibility > 0 || multi_date_search) {
      const weekdayFlights = flights.filter(f => !f.weekend_pricing)
      if (weekdayFlights.length > 0) {
        const bestWeekday = weekdayFlights[0]
        recommendations.push({
          type: 'weekday_savings',
          flight: bestWeekday,
          reason: `Weekday departure saves ${Math.round((1 - 1/1.15) * 100)}% compared to weekend pricing`
        })
      }
    }
  }

  // Enhanced analytics and insights
  let multiDateAnalysis = null
  let priceTrends = null
  let priceAlerts = []
  let roundtripOptions = null
  let calendarData = null

  // Multi-date analysis
  if (departure_flexibility > 0 || multi_date_search) {
    const flightsByDate = {}
    flights.forEach(flight => {
      if (!flightsByDate[flight.search_date]) {
        flightsByDate[flight.search_date] = []
      }
      flightsByDate[flight.search_date].push(flight)
    })

    multiDateAnalysis = dateService.comparePricesAcrossDates(flightsByDate)
    priceTrends = trendAnalyzer.analyzeTrends(flightsByDate)

    if (price_alerts === 'true') {
      priceAlerts = trendAnalyzer.getPriceAlerts(priceTrends)
    }

    if (calendar_view === 'true') {
      calendarData = Object.keys(flightsByDate).map(date => ({
        date,
        min_price: Math.min(...flightsByDate[date].map(f => f.price)),
        flight_count: flightsByDate[date].length,
        best_flight: flightsByDate[date].reduce((best, flight) =>
          flight.price < best.price ? flight : best
        ),
        day_of_week: flightsByDate[date][0].day_of_week,
        is_weekend: flightsByDate[date][0].weekend_pricing
      })).sort((a, b) => new Date(a.date) - new Date(b.date))
    }
  }

  // Roundtrip analysis
  if (trip_type === 'roundtrip' && return_date) {
    // Simulate return flights (in real implementation, this would be another API call)
    const returnFlights = flights.slice(0, 4).map(flight => ({
      ...flight,
      id: flight.id.replace('_', '_RET_'),
      departure: return_date + 'T' + flight.departure.split('T')[1],
      arrival: return_date + 'T' + flight.arrival.split('T')[1],
      price: Math.round(flight.price * 0.9), // Return flights often cheaper
      search_date: return_date
    }))

    roundtripOptions = roundtripService.searchRoundtrip(flights.slice(0, 3), returnFlights)
  }

  // Enhanced statistics
  const stats = {
    total_results: flights.length,
    search_dates: [...new Set(flights.map(f => f.search_date))],
    price_range: flights.length > 0 ? {
      min: Math.min(...flights.map(f => f.price)),
      max: Math.max(...flights.map(f => f.price)),
      average: Math.round(flights.reduce((sum, f) => sum + f.price, 0) / flights.length)
    } : null,
    airlines_available: [...new Set(flights.map(f => f.airline))],
    direct_flights: flights.filter(f => f.stops === 0).length,
    connecting_flights: flights.filter(f => f.stops > 0).length,
    weekend_flights: flights.filter(f => f.weekend_pricing).length,
    weekday_flights: flights.filter(f => !f.weekend_pricing).length
  }

  // Comprehensive response with departure date intelligence
  const response = {
    search_params: {
      from: from.toUpperCase(),
      to: to.toUpperCase(),
      departure_date,
      departure_flexibility: parseInt(departure_flexibility),
      return_date,
      trip_type,
      arrive_by,
      depart_after,
      max_price: max_price ? parseInt(max_price) : null,
      airlines: airlines || null,
      max_stops: stops ? parseInt(stops) : null,
      sort_by,
      price_alerts: price_alerts === 'true',
      calendar_view: calendar_view === 'true',
      multi_date_search: multi_date_search === 'true'
    },
    flights,
    recommendations,
    statistics: stats,
    meta: {
      search_time: new Date().toISOString(),
      results_count: flights.length,
      optimization: [
        arrive_by && 'arrival_time_optimized',
        departure_date && 'departure_date_optimized',
        departure_flexibility > 0 && 'date_flexible_search',
        trip_type === 'roundtrip' && 'roundtrip_optimized'
      ].filter(Boolean).join(', ') || 'standard_search',
      api_version: '3.0',
      features: [
        'departure_date_optimization',
        'arrival_time_optimization',
        'date_flexibility_search',
        'multi_date_comparison',
        'price_trend_analysis',
        'roundtrip_optimization',
        'calendar_integration',
        'price_alerts',
        'weekend_pricing_analysis',
        'smart_sorting',
        'comprehensive_flight_data'
      ]
    }
  }

  // Add optional enhanced features
  if (multiDateAnalysis) {
    response.date_analysis = multiDateAnalysis
  }

  if (priceTrends && priceTrends.length > 0) {
    response.price_trends = priceTrends
  }

  if (priceAlerts.length > 0) {
    response.price_alerts = priceAlerts
  }

  if (roundtripOptions) {
    response.roundtrip_options = roundtripOptions.slice(0, 5) // Top 5 combinations
  }

  if (calendarData) {
    response.calendar_data = calendarData
  }

  res.status(200).json(response)
}
