#!/usr/bin/env python3
"""
Enhanced Flight Search Agent with Multi-Date Capabilities
Implements Tu Agent's research findings for comprehensive flight search automation
Following SOLID principles and enterprise-grade patterns
"""

import asyncio
import json
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union
from urllib.parse import urlencode

import aiohttp

from aican.agents.enhanced_base_agent import (
    AgentResponse,
    ApprovalLevel,
    EnhancedBaseAgent,
    ErrorSeverity,
    ExecutionContext,
    RecoveryStrategy,
)


class SearchType(Enum):
    """Flight search types"""

    ONE_WAY = "one_way"
    ROUND_TRIP = "round_trip"
    MULTI_DATE = "multi_date"
    PRICE_TREND = "price_trend"


class PriceChangeDirection(Enum):
    """Price trend directions"""

    INCREASING = "increasing"
    DECREASING = "decreasing"
    STABLE = "stable"
    VOLATILE = "volatile"


@dataclass
class Airport:
    """Airport information (Single Responsibility)"""

    code: str
    name: str
    city: str
    country: str
    timezone: Optional[str] = None


@dataclass
class FlightSearchRequest:
    """Standardized flight search request (Interface Segregation)"""

    origin: str  # Airport code
    destination: str  # Airport code
    departure_date: date
    return_date: Optional[date] = None
    passengers: int = 1
    cabin_class: str = "economy"
    search_type: SearchType = SearchType.ONE_WAY

    # Multi-date specific
    date_range_start: Optional[date] = None
    date_range_end: Optional[date] = None
    flexible_days: int = 0

    # Price trend specific
    price_analysis: bool = False
    historical_days: int = 30

    def __post_init__(self):
        """Validate request parameters"""
        if self.search_type == SearchType.ROUND_TRIP and not self.return_date:
            raise ValueError("Round trip searches require return_date")

        if self.search_type == SearchType.MULTI_DATE:
            if not self.date_range_start or not self.date_range_end:
                raise ValueError(
                    "Multi-date searches require date_range_start and date_range_end"
                )

        if self.passengers < 1 or self.passengers > 9:
            raise ValueError("Passengers must be between 1 and 9")


@dataclass
class FlightSegment:
    """Individual flight segment information"""

    airline: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    duration_minutes: int
    aircraft_type: Optional[str] = None


@dataclass
class FlightOption:
    """Complete flight option with pricing"""

    id: str
    segments: List[FlightSegment]
    price: float
    currency: str
    booking_url: str
    cabin_class: str
    stops: int
    total_duration_minutes: int
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class PriceTrendData:
    """Price trend analysis data"""

    current_price: float
    historical_average: float
    price_change_percent: float
    direction: PriceChangeDirection
    confidence_score: float  # 0.0 to 1.0
    prediction_7_days: Optional[float] = None
    prediction_30_days: Optional[float] = None


@dataclass
class FlightSearchResult:
    """Comprehensive search results"""

    request: FlightSearchRequest
    flights: List[FlightOption]
    search_timestamp: datetime
    total_results: int
    price_trend: Optional[PriceTrendData] = None
    best_price: Optional[float] = None
    best_duration: Optional[int] = None
    recommendations: List[str] = field(default_factory=list)


# Flight Search Provider Interface (Dependency Inversion Principle)
class IFlightSearchProvider(ABC):
    """Abstract interface for flight search providers"""

    @abstractmethod
    async def search_flights(self, request: FlightSearchRequest) -> List[FlightOption]:
        """Search for flights based on request parameters"""
        pass

    @abstractmethod
    async def get_price_trends(
        self, origin: str, destination: str, days: int
    ) -> PriceTrendData:
        """Get historical price trends for route"""
        pass

    @abstractmethod
    async def validate_airport_code(self, code: str) -> Optional[Airport]:
        """Validate and get airport information"""
        pass


# Concrete implementations (Open/Closed Principle)
class KayakSearchProvider(IFlightSearchProvider):
    """Kayak flight search provider implementation"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.base_url = "https://www.kayak.com/api/search/flights"
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self.session

    async def search_flights(self, request: FlightSearchRequest) -> List[FlightOption]:
        """Search flights using Kayak API"""
        session = await self._get_session()

        # Build search parameters
        params = {
            "origin": request.origin,
            "destination": request.destination,
            "departureDate": request.departure_date.isoformat(),
            "passengers": request.passengers,
            "cabinClass": request.cabin_class,
        }

        if request.return_date:
            params["returnDate"] = request.return_date.isoformat()

        try:
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_kayak_response(data)
                else:
                    logging.error(f"Kayak API error: {response.status}")
                    return []
        except Exception as e:
            logging.error(f"Kayak search failed: {e}")
            return []

    async def get_price_trends(
        self, origin: str, destination: str, days: int
    ) -> PriceTrendData:
        """Get price trends from Kayak"""
        # Simplified implementation - would integrate with actual Kayak price history API
        return PriceTrendData(
            current_price=350.0,
            historical_average=375.0,
            price_change_percent=-6.7,
            direction=PriceChangeDirection.DECREASING,
            confidence_score=0.85,
            prediction_7_days=340.0,
            prediction_30_days=365.0,
        )

    async def validate_airport_code(self, code: str) -> Optional[Airport]:
        """Validate airport code with Kayak"""
        # Simplified validation - would use actual airport database
        airport_db = {
            "NYC": Airport(
                "NYC", "New York City", "New York", "USA", "America/New_York"
            ),
            "LAX": Airport(
                "LAX",
                "Los Angeles International",
                "Los Angeles",
                "USA",
                "America/Los_Angeles",
            ),
            "SFO": Airport(
                "SFO",
                "San Francisco International",
                "San Francisco",
                "USA",
                "America/Los_Angeles",
            ),
            "ORD": Airport(
                "ORD", "Chicago O'Hare", "Chicago", "USA", "America/Chicago"
            ),
        }

        return airport_db.get(code.upper())

    def _parse_kayak_response(self, data: Dict) -> List[FlightOption]:
        """Parse Kayak API response into FlightOption objects"""
        flights = []

        # Simplified parsing - would handle actual Kayak response format
        for flight_data in data.get("flights", []):
            segments = []
            for seg in flight_data.get("segments", []):
                segment = FlightSegment(
                    airline=seg.get("airline", "Unknown"),
                    flight_number=seg.get("flightNumber", ""),
                    origin=seg.get("origin", ""),
                    destination=seg.get("destination", ""),
                    departure_time=datetime.fromisoformat(seg.get("departureTime", "")),
                    arrival_time=datetime.fromisoformat(seg.get("arrivalTime", "")),
                    duration_minutes=seg.get("duration", 0),
                    aircraft_type=seg.get("aircraft"),
                )
                segments.append(segment)

            flight = FlightOption(
                id=flight_data.get("id", ""),
                segments=segments,
                price=flight_data.get("price", 0.0),
                currency=flight_data.get("currency", "USD"),
                booking_url=flight_data.get("bookingUrl", ""),
                cabin_class=flight_data.get("cabinClass", "economy"),
                stops=flight_data.get("stops", 0),
                total_duration_minutes=flight_data.get("totalDuration", 0),
            )
            flights.append(flight)

        return flights

    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


class GoogleFlightsProvider(IFlightSearchProvider):
    """Google Flights search provider implementation"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.base_url = "https://www.googleapis.com/travel/partner/v1/trips/search"

    async def search_flights(self, request: FlightSearchRequest) -> List[FlightOption]:
        """Search flights using Google Flights API"""
        # Implementation would integrate with Google Flights API
        # For now, return mock data
        return []

    async def get_price_trends(
        self, origin: str, destination: str, days: int
    ) -> PriceTrendData:
        """Get price trends from Google Flights"""
        return PriceTrendData(
            current_price=345.0,
            historical_average=360.0,
            price_change_percent=-4.2,
            direction=PriceChangeDirection.DECREASING,
            confidence_score=0.92,
        )

    async def validate_airport_code(self, code: str) -> Optional[Airport]:
        """Validate airport code with Google"""
        return None


# Flight Search Provider Factory (Interface Segregation)
class IFlightSearchProviderFactory(ABC):
    """Factory interface for creating search providers"""

    @abstractmethod
    def create_provider(self, provider_name: str, **kwargs) -> IFlightSearchProvider:
        """Create a flight search provider instance"""
        pass

    @abstractmethod
    def get_available_providers(self) -> List[str]:
        """Get list of available provider names"""
        pass


class FlightSearchProviderFactory(IFlightSearchProviderFactory):
    """Concrete factory for flight search providers"""

    def create_provider(self, provider_name: str, **kwargs) -> IFlightSearchProvider:
        """Create provider instance based on name"""
        providers = {
            "kayak": KayakSearchProvider,
            "google": GoogleFlightsProvider,
        }

        if provider_name not in providers:
            raise ValueError(f"Unknown provider: {provider_name}")

        return providers[provider_name](**kwargs)

    def get_available_providers(self) -> List[str]:
        """Get available provider names"""
        return ["kayak", "google"]


# Enhanced Flight Search Strategy Pattern (Strategy Pattern)
class IFlightSearchStrategy(ABC):
    """Strategy interface for different search approaches"""

    @abstractmethod
    async def execute_search(
        self,
        request: FlightSearchRequest,
        providers: List[IFlightSearchProvider],
    ) -> FlightSearchResult:
        """Execute search strategy"""
        pass


class StandardSearchStrategy(IFlightSearchStrategy):
    """Standard flight search strategy"""

    async def execute_search(
        self,
        request: FlightSearchRequest,
        providers: List[IFlightSearchProvider],
    ) -> FlightSearchResult:
        """Execute standard search across all providers"""
        all_flights = []

        # Search across all providers
        for provider in providers:
            try:
                flights = await provider.search_flights(request)
                all_flights.extend(flights)
            except Exception as e:
                logging.warning(f"Provider search failed: {e}")
                continue

        # Remove duplicates and sort by price
        unique_flights = self._deduplicate_flights(all_flights)
        sorted_flights = sorted(unique_flights, key=lambda f: f.price)

        # Generate recommendations
        recommendations = self._generate_recommendations(sorted_flights)

        return FlightSearchResult(
            request=request,
            flights=sorted_flights,
            search_timestamp=datetime.now(),
            total_results=len(sorted_flights),
            best_price=sorted_flights[0].price if sorted_flights else None,
            best_duration=min(f.total_duration_minutes for f in sorted_flights)
            if sorted_flights
            else None,
            recommendations=recommendations,
        )

    def _deduplicate_flights(self, flights: List[FlightOption]) -> List[FlightOption]:
        """Remove duplicate flights based on segments and price"""
        seen = set()
        unique_flights = []

        for flight in flights:
            # Create a key based on segments and price
            key = (
                tuple(
                    (seg.airline, seg.flight_number, seg.departure_time)
                    for seg in flight.segments
                ),
                flight.price,
            )

            if key not in seen:
                seen.add(key)
                unique_flights.append(flight)

        return unique_flights

    def _generate_recommendations(self, flights: List[FlightOption]) -> List[str]:
        """Generate search recommendations"""
        if not flights:
            return ["No flights found. Try different dates or airports."]

        recommendations = []

        # Price recommendation
        if len(flights) > 1:
            price_diff = flights[-1].price - flights[0].price
            if price_diff > 100:
                recommendations.append(f"Cheapest option saves ${price_diff:.0f}")

        # Duration recommendation
        direct_flights = [f for f in flights if f.stops == 0]
        if direct_flights and len(flights) > len(direct_flights):
            recommendations.append(f"{len(direct_flights)} direct flights available")

        # Booking timing recommendation
        recommendations.append("Book soon - prices may increase closer to departure")

        return recommendations


class MultiDateSearchStrategy(IFlightSearchStrategy):
    """Multi-date search strategy with flexible date handling"""

    async def execute_search(
        self,
        request: FlightSearchRequest,
        providers: List[IFlightSearchProvider],
    ) -> FlightSearchResult:
        """Execute multi-date search across date range"""
        if not request.date_range_start or not request.date_range_end:
            raise ValueError("Multi-date search requires date range")

        all_results = []
        current_date = request.date_range_start

        # Search each date in range
        while current_date <= request.date_range_end:
            date_request = FlightSearchRequest(
                origin=request.origin,
                destination=request.destination,
                departure_date=current_date,
                passengers=request.passengers,
                cabin_class=request.cabin_class,
                search_type=SearchType.ONE_WAY,
            )

            # Use standard strategy for each date
            standard_strategy = StandardSearchStrategy()
            date_result = await standard_strategy.execute_search(
                date_request, providers
            )
            all_results.extend(date_result.flights)

            current_date += timedelta(days=1)

        # Sort by price across all dates
        sorted_flights = sorted(all_results, key=lambda f: f.price)

        # Find best dates
        best_dates = self._find_best_dates(sorted_flights)

        return FlightSearchResult(
            request=request,
            flights=sorted_flights,
            search_timestamp=datetime.now(),
            total_results=len(sorted_flights),
            best_price=sorted_flights[0].price if sorted_flights else None,
            recommendations=[f"Best prices found on: {', '.join(best_dates)}"],
        )

    def _find_best_dates(self, flights: List[FlightOption]) -> List[str]:
        """Find dates with best prices"""
        if not flights:
            return []

        # Group flights by departure date
        date_prices = {}
        for flight in flights:
            if flight.segments:
                date_key = flight.segments[0].departure_time.date().isoformat()
                if date_key not in date_prices:
                    date_prices[date_key] = []
                date_prices[date_key].append(flight.price)

        # Find dates with lowest average prices
        date_avg_prices = {
            date: sum(prices) / len(prices) for date, prices in date_prices.items()
        }

        # Return top 3 best dates
        best_dates = sorted(date_avg_prices.items(), key=lambda x: x[1])[:3]
        return [date for date, _ in best_dates]


# Main Flight Search Agent (Dependency Inversion Principle)
class FlightSearchAgent(EnhancedBaseAgent):
    """
    Enhanced Flight Search Agent with Multi-Date and Price Trend Capabilities

    Features:
    - Multi-provider search aggregation
    - Flexible date range searches
    - Price trend analysis and predictions
    - Intelligent recommendations
    - Enterprise-grade error handling and logging
    """

    def __init__(
        self,
        provider_factory: Optional[IFlightSearchProviderFactory] = None,
        default_providers: List[str] = None,
    ):
        super().__init__(
            agent_id="flight_search_agent",
            agent_type="specialized",
            capabilities=["flight_search", "price_analysis", "multi_date_search"],
            approval_level=ApprovalLevel.AUTOMATIC,
        )

        self.provider_factory = provider_factory or FlightSearchProviderFactory()
        self.default_providers = default_providers or ["kayak"]
        self.providers: List[IFlightSearchProvider] = []

        # Search strategies
        self.strategies = {
            SearchType.ONE_WAY: StandardSearchStrategy(),
            SearchType.ROUND_TRIP: StandardSearchStrategy(),
            SearchType.MULTI_DATE: MultiDateSearchStrategy(),
            SearchType.PRICE_TREND: StandardSearchStrategy(),
        }

    async def initialize_providers(
        self, provider_configs: Dict[str, Dict] = None
    ) -> None:
        """Initialize flight search providers"""
        provider_configs = provider_configs or {}

        for provider_name in self.default_providers:
            try:
                config = provider_configs.get(provider_name, {})
                provider = self.provider_factory.create_provider(
                    provider_name, **config
                )
                self.providers.append(provider)
                logging.info(f"Initialized provider: {provider_name}")
            except Exception as e:
                logging.error(f"Failed to initialize provider {provider_name}: {e}")

    async def search_flights(
        self,
        request: FlightSearchRequest,
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[FlightSearchResult]:
        """
        Main flight search method with comprehensive error handling

        Args:
            request: Flight search parameters
            context: Execution context for tracking

        Returns:
            AgentResponse with FlightSearchResult
        """
        if not context:
            context = ExecutionContext()

        try:
            # Validate request
            await self._validate_search_request(request)

            # Initialize providers if needed
            if not self.providers:
                await self.initialize_providers()

            # Select and execute search strategy
            strategy = self.strategies[request.search_type]
            result = await strategy.execute_search(request, self.providers)

            # Add price trend analysis if requested
            if request.price_analysis and self.providers:
                try:
                    trend_data = await self.providers[0].get_price_trends(
                        request.origin,
                        request.destination,
                        request.historical_days,
                    )
                    result.price_trend = trend_data
                except Exception as e:
                    logging.warning(f"Price trend analysis failed: {e}")

            # Log successful search
            logging.info(
                f"Flight search completed: {request.origin} -> {request.destination}, "
                f"{result.total_results} results, best price: ${result.best_price}"
            )

            return AgentResponse(
                success=True,
                data=result,
                message=f"Found {result.total_results} flight options",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Flight search failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def get_price_alerts(
        self,
        routes: List[Tuple[str, str]],
        threshold_percent: float = 10.0,
    ) -> Dict[str, PriceTrendData]:
        """Get price alerts for multiple routes"""
        alerts = {}

        for origin, destination in routes:
            try:
                if self.providers:
                    trend_data = await self.providers[0].get_price_trends(
                        origin, destination, 30
                    )

                    # Check if price change exceeds threshold
                    if abs(trend_data.price_change_percent) >= threshold_percent:
                        alerts[f"{origin}-{destination}"] = trend_data
            except Exception as e:
                logging.warning(
                    f"Price alert check failed for {origin}-{destination}: {e}"
                )

        return alerts

    async def validate_airports(
        self, airport_codes: List[str]
    ) -> Dict[str, Optional[Airport]]:
        """Validate multiple airport codes"""
        results = {}

        if not self.providers:
            await self.initialize_providers()

        for code in airport_codes:
            try:
                if self.providers:
                    airport = await self.providers[0].validate_airport_code(code)
                    results[code] = airport
            except Exception as e:
                logging.warning(f"Airport validation failed for {code}: {e}")
                results[code] = None

        return results

    async def _validate_search_request(self, request: FlightSearchRequest) -> None:
        """Validate flight search request parameters"""
        # Validate airport codes
        airports = await self.validate_airports([request.origin, request.destination])

        if not airports.get(request.origin):
            raise ValueError(f"Invalid origin airport code: {request.origin}")

        if not airports.get(request.destination):
            raise ValueError(f"Invalid destination airport code: {request.destination}")

        # Validate dates
        if request.departure_date < date.today():
            raise ValueError("Departure date cannot be in the past")

        if request.return_date and request.return_date < request.departure_date:
            raise ValueError("Return date cannot be before departure date")

    async def cleanup(self) -> None:
        """Cleanup resources"""
        for provider in self.providers:
            if hasattr(provider, "close"):
                await provider.close()


# Usage example and testing
if __name__ == "__main__":

    async def test_flight_search():
        """Test the flight search agent"""
        agent = FlightSearchAgent()

        # Test standard search
        request = FlightSearchRequest(
            origin="NYC",
            destination="LAX",
            departure_date=date.today() + timedelta(days=30),
            passengers=1,
            search_type=SearchType.ONE_WAY,
        )

        response = await agent.search_flights(request)
        print(f"Search result: {response.success}, {response.message}")

        if response.success and response.data:
            result = response.data
            print(f"Found {result.total_results} flights")
            if result.flights:
                print(f"Best price: ${result.best_price}")
                print(f"Recommendations: {result.recommendations}")

        # Test multi-date search
        multi_request = FlightSearchRequest(
            origin="NYC",
            destination="SFO",
            departure_date=date.today() + timedelta(days=20),
            passengers=2,
            search_type=SearchType.MULTI_DATE,
            date_range_start=date.today() + timedelta(days=20),
            date_range_end=date.today() + timedelta(days=25),
        )

        multi_response = await agent.search_flights(multi_request)
        print(f"Multi-date search: {multi_response.success}, {multi_response.message}")

        await agent.cleanup()

    # Run test
    asyncio.run(test_flight_search())
