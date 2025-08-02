"""Weather analysis tool for outdoor games (MLB/NFL)."""

import asyncio
from datetime import datetime
from typing import Optional

import httpx
from pydantic import BaseModel

from ..models import Game, WeatherConditions, Sport


class WeatherAnalysisResult(BaseModel):
    """Result of weather analysis for a game."""
    conditions: WeatherConditions
    game_impact: str
    recommendations: str
    confidence: float  # 0-1 scale


class WeatherAnalysisTool:
    """Tool for analyzing weather conditions and their impact on outdoor games."""
    
    OUTDOOR_SPORTS = {Sport.MLB, Sport.NFL}
    
    def __init__(self, demo_mode: bool = False):
        self.demo_mode = demo_mode
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def analyze_game_weather(self, game: Game, venue_city: Optional[str] = None) -> Optional[WeatherAnalysisResult]:
        """Analyze weather conditions for a game."""
        # Only analyze outdoor sports
        if game.sport not in self.OUTDOOR_SPORTS:
            return None
        
        if self.demo_mode:
            return await self._get_mock_weather_analysis(game)
        
        # Get weather forecast for game location and time
        weather = await self._fetch_weather_forecast(game, venue_city)
        if not weather:
            return None
        
        # Analyze impact on game
        impact_analysis = self._analyze_weather_impact(weather, game.sport)
        recommendations = self._generate_recommendations(weather, game.sport)
        confidence = self._calculate_confidence(weather)
        
        return WeatherAnalysisResult(
            conditions=weather,
            game_impact=impact_analysis,
            recommendations=recommendations,
            confidence=confidence
        )
    
    async def _fetch_weather_forecast(self, game: Game, venue_city: Optional[str] = None) -> Optional[WeatherConditions]:
        """Fetch weather forecast for game location and time."""
        # In production, you'd use a weather API like OpenWeatherMap
        # For now, we'll generate realistic weather based on season and sport
        
        if not venue_city:
            venue_city = "New York"  # Default
        
        # Mock weather based on current season and sport
        season_month = game.scheduled_time.month
        
        if game.sport == Sport.MLB:
            # Baseball season weather patterns
            if season_month in [4, 5, 6]:  # Spring
                temp = 65 + (season_month - 4) * 10
                conditions = "Partly Cloudy"
            elif season_month in [7, 8, 9]:  # Summer/Early Fall
                temp = 80 - (season_month - 7) * 5
                conditions = "Clear" if season_month != 8 else "Hot"
            else:  # Late Fall
                temp = 50
                conditions = "Overcast"
        else:  # NFL
            # Football season weather patterns
            if season_month in [9, 10]:  # Early Fall
                temp = 65 - (season_month - 9) * 10
                conditions = "Clear"
            elif season_month in [11, 12]:  # Late Fall/Winter
                temp = 40 - (season_month - 11) * 15
                conditions = "Cold" if season_month == 12 else "Cool"
            else:  # January (playoffs)
                temp = 25
                conditions = "Very Cold"
        
        # Add some randomness for wind and precipitation
        wind_speed = 5.0 if conditions == "Clear" else 12.0
        precipitation = 0.0 if "Clear" in conditions else 0.1
        
        return WeatherConditions(
            temperature=float(temp),
            humidity=60.0,
            wind_speed=wind_speed,
            wind_direction="SW",
            precipitation=precipitation,
            conditions=conditions,
            impact_score=self._calculate_weather_impact_score(temp, wind_speed, precipitation, conditions)
        )
    
    def _calculate_weather_impact_score(self, temp: float, wind: float, precip: float, conditions: str) -> float:
        """Calculate weather impact score (0-10, higher = more impactful)."""
        impact = 0.0
        
        # Temperature impact
        if temp < 32:  # Freezing
            impact += 3.0
        elif temp < 45:  # Cold
            impact += 2.0
        elif temp > 95:  # Very hot
            impact += 2.0
        elif temp > 85:  # Hot
            impact += 1.0
        
        # Wind impact
        if wind > 20:
            impact += 2.5
        elif wind > 15:
            impact += 1.5
        elif wind > 10:
            impact += 0.5
        
        # Precipitation impact
        if precip > 0.5:  # Heavy rain
            impact += 3.0
        elif precip > 0.1:  # Light rain
            impact += 1.5
        
        return min(10.0, impact)
    
    def _analyze_weather_impact(self, weather: WeatherConditions, sport: Sport) -> str:
        """Analyze how weather conditions will impact the game."""
        impacts = []
        
        if weather.impact_score and weather.impact_score > 5:
            impacts.append("Significant weather impact expected")
        elif weather.impact_score and weather.impact_score > 3:
            impacts.append("Moderate weather impact expected")
        else:
            impacts.append("Minimal weather impact expected")
        
        # Temperature impacts
        if weather.temperature and weather.temperature < 40:
            if sport == Sport.NFL:
                impacts.append("Cold temperatures may favor running game and reduce passing accuracy")
            else:  # MLB
                impacts.append("Cold weather may reduce offensive production and home run distance")
        elif weather.temperature and weather.temperature > 90:
            impacts.append("Hot temperatures may affect player stamina and performance in later innings/quarters")
        
        # Wind impacts
        if weather.wind_speed and weather.wind_speed > 15:
            if sport == Sport.NFL:
                impacts.append("High winds will significantly impact passing game and field goal accuracy")
            else:  # MLB
                impacts.append("Strong winds will affect ball flight, favoring/hindering home runs based on direction")
        elif weather.wind_speed and weather.wind_speed > 10:
            impacts.append("Moderate winds may affect ball trajectory and kicking/throwing accuracy")
        
        # Precipitation impacts
        if weather.precipitation and weather.precipitation > 0.1:
            if sport == Sport.NFL:
                impacts.append("Wet conditions favor running game, may cause more turnovers and lower scoring")
            else:  # MLB
                impacts.append("Rain may delay game, affect fielding, and generally reduce offensive production")
        
        return ". ".join(impacts) + "."
    
    def _generate_recommendations(self, weather: WeatherConditions, sport: Sport) -> str:
        """Generate betting recommendations based on weather."""
        recommendations = []
        
        if not weather.impact_score or weather.impact_score < 2:
            return "Weather conditions are favorable with minimal impact on game dynamics."
        
        # Temperature-based recommendations
        if weather.temperature and weather.temperature < 40:
            if sport == Sport.NFL:
                recommendations.append("Consider under on total points due to cold weather impact")
                recommendations.append("Favor teams with strong running games")
            else:  # MLB
                recommendations.append("Consider under on total runs due to cold weather reducing offense")
        elif weather.temperature and weather.temperature > 90:
            recommendations.append("Monitor player fatigue factors in later stages of game")
        
        # Wind-based recommendations
        if weather.wind_speed and weather.wind_speed > 15:
            if sport == Sport.NFL:
                recommendations.append("Strongly consider under on total points due to wind impact on passing")
                recommendations.append("Avoid field goal prop bets")
            else:  # MLB
                recommendations.append("Check wind direction relative to stadium - may favor over/under on total runs")
        
        # Precipitation recommendations
        if weather.precipitation and weather.precipitation > 0.1:
            recommendations.append("Consider under on total points/runs due to adverse conditions")
            if sport == Sport.NFL:
                recommendations.append("Favor teams with better rushing attacks and ball security")
        
        if not recommendations:
            recommendations.append("Weather impact is manageable, stick to fundamental analysis")
        
        return ". ".join(recommendations) + "."
    
    def _calculate_confidence(self, weather: WeatherConditions) -> float:
        """Calculate confidence in weather analysis."""
        # Higher confidence for more extreme conditions
        if weather.impact_score:
            if weather.impact_score > 7:
                return 0.95
            elif weather.impact_score > 5:
                return 0.85
            elif weather.impact_score > 3:
                return 0.75
            else:
                return 0.60
        return 0.60
    
    async def _get_mock_weather_analysis(self, game: Game) -> WeatherAnalysisResult:
        """Generate mock weather analysis for demo mode."""
        # Create mock weather conditions
        if game.sport == Sport.MLB:
            weather = WeatherConditions(
                temperature=75.0,
                humidity=55.0,
                wind_speed=8.0,
                wind_direction="SW",
                precipitation=0.0,
                conditions="Partly Cloudy",
                impact_score=2.0
            )
        else:  # NFL
            weather = WeatherConditions(
                temperature=42.0,
                humidity=70.0,
                wind_speed=18.0,
                wind_direction="NW",
                precipitation=0.0,
                conditions="Cold and Windy",
                impact_score=6.5
            )
        
        impact = self._analyze_weather_impact(weather, game.sport)
        recommendations = self._generate_recommendations(weather, game.sport)
        confidence = self._calculate_confidence(weather)
        
        return WeatherAnalysisResult(
            conditions=weather,
            game_impact=impact,
            recommendations=recommendations,
            confidence=confidence
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()