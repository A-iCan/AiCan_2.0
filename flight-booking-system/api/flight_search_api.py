#!/usr/bin/env python3
"""
Flight Search API with Arrival-By Functionality
FastAPI implementation with SOLID principles
"""

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import json
import random
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Flight Search API",
    description="Enhanced flight search with arrival-by functionality",
    version="2.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for request/response
class SearchCriteria(BaseModel):
    """Base search criteria"""
    origin: str = Field(..., description="Origin airport code")
    destination: str = Field(..., description="Destination airport code")
    departure_date: Optional[str] = Field(None, description="Departure date (ISO format)")
    return_date: Optional[str] = Field(None, description="Return date for round trip")
    passengers: int = Field(1, ge=1, le=9, description="Number of passengers")
    cabin_class: str = Field("economy", description="Cabin class")

    @validator('origin', 'destination')
    def validate_airport_code(cls, v):
        if not v or len(v) != 3:
            raise ValueError("Airport code must be 3 characters")
        return v.upper()

class EnhancedSearchCriteria(SearchCriteria):
    """Enhanced search with arrival-by support"""
    arrival_by: Optional[str] = Field(None, description="Arrive by this time (ISO format)")
    search_mode: str = Field("departure", description="Search mode: departure or arrival")
    max_stops: Optional[int] = Field(None, ge=0, le=3, description="Maximum number of stops")
    preferred_airlines: Optional[List[str]] = Field(None, description="Preferred airlines")
    price_range: Optional[Dict[str, float]] = Field(None, description="Price range filter")

    @validator('search_mode')
    def validate_search_mode(cls, v):
        if v not in ['departure', 'arrival']:
            raise ValueError("Search mode must be 'departure' or 'arrival'")
        return v

    @validator('arrival_by')
    def validate_arrival_time(cls, v, values):
        if v and values.get('search_mode') == 'arrival':
            try:
                arrival_time = datetime.fromisoformat(v.replace('Z', '+00:00'))
                if arrival_time < datetime.now():
                    raise ValueError("Arrival time must be in the future")
            except:
                raise ValueError("Invalid arrival time format")
        return v

class Airport(BaseModel):
    """Airport information"""
    code: str
    name: str
    city: str

class Flight(BaseModel):
    """Flight information"""
    id: str
    airline: str
    flight_number: str
    origin: Airport
    destination: Airport
    departure: datetime
    arrival: datetime
    price: float
    available_seats: int
    aircraft: str
    duration: Optional[int] = None
    stops: Optional[int] = 0

class FlightSearchResponse(BaseModel):
    """Search response"""
    success: bool
    count: int
    flights: List[Flight]
    search_time: float
    cached: bool = False

class FlightDetailsResponse(BaseModel):
    """Flight details response"""
    flight: Flight
    amenities: List[str]
    baggage: Dict[str, int]
    meal: str
    entertainment: bool
    wifi: bool

# Service interfaces (Dependency Injection)
class IFlightDataProvider:
    """Interface for flight data provider"""
    async def fetch_flights(self, params: Dict) -> List[Dict]:
        raise NotImplementedError

    async def validate_availability(self, flight_id: str) -> bool:
        raise NotImplementedError

class ICacheService:
    """Interface for cache service"""
    async def get(self, key: str) -> Optional[Any]:
        raise NotImplementedError

    async def set(self, key: str, value: Any, ttl: int) -> None:
        raise NotImplementedError

# Service implementations
class MockFlightDataProvider(IFlightDataProvider):
    """Mock flight data provider for testing"""

    async def fetch_flights(self, params: Dict) -> List[Dict]:
        """Generate mock flight data"""
        flights = []
        for i in range(random.randint(10, 30)):
            departure = datetime.now() + timedelta(hours=random.randint(2, 48))
            arrival = departure + timedelta(hours=random.randint(2, 10))

            flights.append({
                'id': f'FL{random.randint(1000, 9999)}',
                'airline': random.choice(['Delta', 'United', 'American', 'Southwest']),
                'flight_number': f'{random.choice(["DL", "UA", "AA", "WN"])}{random.randint(100, 999)}',
                'origin': {
                    'code': params.get('origin', 'JFK'),
                    'name': f'{params.get("origin", "JFK")} International',
                    'city': 'New York'
                },
                'destination': {
                    'code': params.get('destination', 'LAX'),
                    'name': f'{params.get("destination", "LAX")} International',
                    'city': 'Los Angeles'
                },
                'departure': departure.isoformat(),
                'arrival': arrival.isoformat(),
                'price': random.randint(150, 1500),
                'available_seats': random.randint(0, 200),
                'aircraft': random.choice(['Boeing 737', 'Airbus A320', 'Boeing 787']),
                'duration': int((arrival - departure).total_seconds() / 60),
                'stops': random.randint(0, 2)
            })

        return flights

    async def validate_availability(self, flight_id: str) -> bool:
        """Validate flight availability"""
        return True  # Mock always returns available

class InMemoryCacheService(ICacheService):
    """Simple in-memory cache implementation"""

    def __init__(self):
        self.cache = {}
        self.expiry = {}

    async def get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        if key in self.cache:
            if datetime.now() < self.expiry.get(key, datetime.max):
                return self.cache[key]
            else:
                del self.cache[key]
                del self.expiry[key]
        return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set cached value with TTL"""
        self.cache[key] = value
        self.expiry[key] = datetime.now() + timedelta(seconds=ttl)

# Dependency injection
flight_provider = MockFlightDataProvider()
cache_service = InMemoryCacheService()

# API Endpoints

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Flight Search API with Arrival-By Functionality",
        "version": "2.0.0",
        "endpoints": {
            "search": "/api/flights/search",
            "search_by_arrival": "/api/flights/search-by-arrival",
            "flight_details": "/api/flights/{flight_id}",
            "health": "/health"
        }
    }

@app.post("/api/flights/search", response_model=FlightSearchResponse)
async def search_flights(criteria: SearchCriteria):
    """Standard flight search by departure"""
    try:
        start_time = datetime.now()

        # Check cache
        cache_key = f"search:{criteria.origin}:{criteria.destination}:{criteria.departure_date}"
        cached_results = await cache_service.get(cache_key)

        if cached_results:
            return FlightSearchResponse(
                success=True,
                count=len(cached_results),
                flights=cached_results,
                search_time=(datetime.now() - start_time).total_seconds(),
                cached=True
            )

        # Fetch from provider
        params = {
            'origin': criteria.origin,
            'destination': criteria.destination,
            'departure_date': criteria.departure_date,
            'passengers': criteria.passengers
        }

        raw_flights = await flight_provider.fetch_flights(params)

        # Transform to Flight objects
        flights = []
        for raw in raw_flights:
            flight = Flight(
                id=raw['id'],
                airline=raw['airline'],
                flight_number=raw['flight_number'],
                origin=Airport(**raw['origin']),
                destination=Airport(**raw['destination']),
                departure=datetime.fromisoformat(raw['departure']),
                arrival=datetime.fromisoformat(raw['arrival']),
                price=raw['price'],
                available_seats=raw['available_seats'],
                aircraft=raw['aircraft'],
                duration=raw.get('duration'),
                stops=raw.get('stops', 0)
            )
            flights.append(flight)

        # Filter by available seats
        flights = [f for f in flights if f.available_seats >= criteria.passengers]

        # Sort by price
        flights.sort(key=lambda x: x.price)

        # Cache results
        await cache_service.set(cache_key, flights, 300)

        return FlightSearchResponse(
            success=True,
            count=len(flights),
            flights=flights,
            search_time=(datetime.now() - start_time).total_seconds(),
            cached=False
        )

    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/flights/search-by-arrival", response_model=FlightSearchResponse)
async def search_by_arrival(criteria: EnhancedSearchCriteria):
    """Search flights by arrival time"""
    try:
        start_time = datetime.now()

        if not criteria.arrival_by:
            raise HTTPException(
                status_code=400,
                detail="arrival_by parameter is required for arrival search"
            )

        # Parse arrival target
        target_arrival = datetime.fromisoformat(
            criteria.arrival_by.replace('Z', '+00:00')
        )

        # Calculate search window
        # Estimate flight duration (mock: 3-8 hours)
        estimated_duration = 5 * 60  # 5 hours in minutes
        latest_departure = target_arrival - timedelta(minutes=estimated_duration + 60)

        # Fetch flights
        params = {
            'origin': criteria.origin,
            'destination': criteria.destination,
            'departure_date': latest_departure.isoformat(),
            'passengers': criteria.passengers
        }

        raw_flights = await flight_provider.fetch_flights(params)

        # Transform and filter by arrival time
        eligible_flights = []
        for raw in raw_flights:
            flight_arrival = datetime.fromisoformat(raw['arrival'])

            # Only include flights arriving before target
            if flight_arrival <= target_arrival:
                flight = Flight(
                    id=raw['id'],
                    airline=raw['airline'],
                    flight_number=raw['flight_number'],
                    origin=Airport(**raw['origin']),
                    destination=Airport(**raw['destination']),
                    departure=datetime.fromisoformat(raw['departure']),
                    arrival=flight_arrival,
                    price=raw['price'],
                    available_seats=raw['available_seats'],
                    aircraft=raw['aircraft'],
                    duration=raw.get('duration'),
                    stops=raw.get('stops', 0)
                )

                # Apply additional filters
                if criteria.max_stops is not None and flight.stops > criteria.max_stops:
                    continue

                if criteria.preferred_airlines and flight.airline not in criteria.preferred_airlines:
                    continue

                if criteria.price_range:
                    if flight.price < criteria.price_range.get('min', 0):
                        continue
                    if flight.price > criteria.price_range.get('max', float('inf')):
                        continue

                eligible_flights.append(flight)

        # Rank by arrival proximity and price
        eligible_flights.sort(
            key=lambda f: (
                abs((f.arrival - target_arrival).total_seconds()),
                f.price
            )
        )

        return FlightSearchResponse(
            success=True,
            count=len(eligible_flights),
            flights=eligible_flights[:20],  # Return top 20
            search_time=(datetime.now() - start_time).total_seconds(),
            cached=False
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Arrival search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/flights/{flight_id}", response_model=FlightDetailsResponse)
async def get_flight_details(flight_id: str):
    """Get detailed flight information"""
    try:
        # Validate flight exists
        is_available = await flight_provider.validate_availability(flight_id)

        if not is_available:
            raise HTTPException(status_code=404, detail="Flight not found")

        # Mock flight details
        flight = Flight(
            id=flight_id,
            airline="Delta",
            flight_number="DL123",
            origin=Airport(code="JFK", name="JFK International", city="New York"),
            destination=Airport(code="LAX", name="LAX International", city="Los Angeles"),
            departure=datetime.now() + timedelta(hours=24),
            arrival=datetime.now() + timedelta(hours=29),
            price=450.00,
            available_seats=45,
            aircraft="Boeing 787",
            duration=300,
            stops=0
        )

        return FlightDetailsResponse(
            flight=flight,
            amenities=["WiFi", "Entertainment", "Power Outlets"],
            baggage={"carry": 1, "checked": 2},
            meal="Complimentary meal",
            entertainment=True,
            wifi=True
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Flight details error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/flights/optimal/{destination}")
async def get_optimal_arrivals(
    destination: str,
    arrival_by: str = Query(..., description="Target arrival time"),
    max_results: int = Query(10, le=50)
):
    """Get optimal flights for arriving at destination"""
    try:
        target_arrival = datetime.fromisoformat(arrival_by.replace('Z', '+00:00'))

        # Search from multiple common origins
        origins = ['JFK', 'LAX', 'ORD', 'ATL', 'DFW']
        all_flights = []

        for origin in origins:
            params = {
                'origin': origin,
                'destination': destination,
                'departure_date': (target_arrival - timedelta(hours=12)).isoformat(),
                'passengers': 1
            }

            raw_flights = await flight_provider.fetch_flights(params)

            for raw in raw_flights[:5]:  # Limit per origin
                flight_arrival = datetime.fromisoformat(raw['arrival'])

                if flight_arrival <= target_arrival:
                    flight = Flight(
                        id=raw['id'],
                        airline=raw['airline'],
                        flight_number=raw['flight_number'],
                        origin=Airport(**raw['origin']),
                        destination=Airport(**raw['destination']),
                        departure=datetime.fromisoformat(raw['departure']),
                        arrival=flight_arrival,
                        price=raw['price'],
                        available_seats=raw['available_seats'],
                        aircraft=raw['aircraft'],
                        duration=raw.get('duration'),
                        stops=raw.get('stops', 0)
                    )
                    all_flights.append(flight)

        # Rank by combined score
        all_flights.sort(
            key=lambda f: (
                abs((f.arrival - target_arrival).total_seconds()) * 0.4 +
                f.price * 0.3 +
                f.duration * 0.2 +
                f.stops * 100 * 0.1
            )
        )

        return {
            "success": True,
            "destination": destination,
            "target_arrival": arrival_by,
            "count": len(all_flights[:max_results]),
            "flights": all_flights[:max_results]
        }

    except Exception as e:
        logger.error(f"Optimal arrivals error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0"
    }

@app.get("/api/stats")
async def get_stats():
    """Get API statistics"""
    return {
        "total_searches": random.randint(1000, 5000),
        "cache_hit_rate": 0.75,
        "average_response_time": 0.234,
        "active_sessions": random.randint(10, 50)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)