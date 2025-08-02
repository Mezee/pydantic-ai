"""Research Agent - Gathers supplementary data for informed decision making."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from ..models import Game, Team, Sport
from ..tools import InjuryResearchTool, WeatherAnalysisTool


class ResearchAgent:
    """Agent responsible for gathering supplementary research data."""
    
    def __init__(self, tavily_api_key: str, demo_mode: bool = False):
        self.injury_tool = InjuryResearchTool(tavily_api_key, demo_mode)
        self.weather_tool = WeatherAnalysisTool(demo_mode)
        self.research_cache = {}  # Cache research results to avoid duplicate API calls
    
    async def conduct_comprehensive_research(
        self, 
        games: List[Game], 
        teams: List[Team]
    ) -> Dict[str, dict]:
        """Conduct comprehensive research for all games."""
        research_results = {}
        
        # Create team lookup
        team_lookup = {team.id: team for team in teams}
        
        # Research each game
        tasks = []
        for game in games:
            task = asyncio.create_task(self._research_single_game(game, team_lookup))
            tasks.append((str(game.id), task))
        
        # Wait for all research to complete
        for game_id, task in tasks:
            try:
                research_results[game_id] = await task
            except Exception as e:
                research_results[game_id] = {
                    'error': str(e),
                    'injury_data': {},
                    'weather_data': None
                }
        
        return research_results
    
    async def _research_single_game(self, game: Game, team_lookup: Dict) -> dict:
        """Research a single game comprehensively."""
        home_team = team_lookup.get(game.home_team_id)
        away_team = team_lookup.get(game.away_team_id)
        
        if not home_team or not away_team:
            raise ValueError(f"Teams not found for game {game.id}")
        
        # Research both teams' injuries and weather conditions in parallel
        tasks = [
            self._research_team_health(home_team, game.scheduled_time),
            self._research_team_health(away_team, game.scheduled_time),
            self._research_weather_impact(game)
        ]
        
        home_health, away_health, weather_data = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle any exceptions
        if isinstance(home_health, Exception):
            home_health = {'error': str(home_health)}
        if isinstance(away_health, Exception):
            away_health = {'error': str(away_health)}
        if isinstance(weather_data, Exception):
            weather_data = {'error': str(weather_data)}
        
        return {
            'injury_data': {
                'home_team': home_health,
                'away_team': away_health
            },
            'weather_data': weather_data,
            'research_timestamp': datetime.now()
        }
    
    async def _research_team_health(self, team: Team, game_date: datetime) -> dict:
        """Research team health and injury status."""
        cache_key = f"{team.id}_{game_date.date()}"
        
        # Check cache first
        if cache_key in self.research_cache:
            cached_data = self.research_cache[cache_key]
            # Use cached data if less than 2 hours old
            if (datetime.now() - cached_data['timestamp']).total_seconds() < 7200:
                return cached_data['data']
        
        try:
            health_score = await self.injury_tool.research_team_injuries(team, game_date)
            
            result = {
                'team_name': team.name,
                'health_score': health_score.health_score,
                'impact_assessment': health_score.impact_assessment,
                'key_injuries': [
                    {
                        'player': injury.player_name,
                        'injury_type': injury.injury_type,
                        'status': injury.status,
                        'impact_level': injury.impact_level
                    }
                    for injury in health_score.key_injuries
                ],
                'last_updated': health_score.last_updated
            }
            
            # Cache the result
            self.research_cache[cache_key] = {
                'data': result,
                'timestamp': datetime.now()
            }
            
            return result
            
        except Exception as e:
            return {'error': f"Failed to research {team.name} injuries: {str(e)}"}
    
    async def _research_weather_impact(self, game: Game) -> Optional[dict]:
        """Research weather conditions and their impact on the game."""
        # Only research weather for outdoor sports
        if game.sport not in {Sport.MLB, Sport.NFL}:
            return None
        
        cache_key = f"weather_{game.id}_{game.scheduled_time.date()}"
        
        # Check cache first
        if cache_key in self.research_cache:
            cached_data = self.research_cache[cache_key]
            # Use cached data if less than 4 hours old
            if (datetime.now() - cached_data['timestamp']).total_seconds() < 14400:
                return cached_data['data']
        
        try:
            weather_analysis = await self.weather_tool.analyze_game_weather(game)
            
            if not weather_analysis:
                return None
            
            result = {
                'conditions': {
                    'temperature': weather_analysis.conditions.temperature,
                    'wind_speed': weather_analysis.conditions.wind_speed,
                    'wind_direction': weather_analysis.conditions.wind_direction,
                    'precipitation': weather_analysis.conditions.precipitation,
                    'conditions': weather_analysis.conditions.conditions,
                    'impact_score': weather_analysis.conditions.impact_score
                },
                'game_impact': weather_analysis.game_impact,
                'betting_recommendations': weather_analysis.recommendations,
                'confidence': weather_analysis.confidence
            }
            
            # Cache the result
            self.research_cache[cache_key] = {
                'data': result,
                'timestamp': datetime.now()
            }
            
            return result
            
        except Exception as e:
            return {'error': f"Failed to research weather: {str(e)}"}
    
    async def get_injury_summary(self, team_ids: List[str]) -> Dict[str, dict]:
        """Get injury summaries for multiple teams."""
        summaries = {}
        
        for team_id in team_ids:
            # Look for cached injury data
            cached_entries = [
                (key, data) for key, data in self.research_cache.items()
                if key.startswith(team_id) and 'injury' in str(data.get('data', {}))
            ]
            
            if cached_entries:
                # Use most recent cached entry
                latest_entry = max(cached_entries, key=lambda x: x[1]['timestamp'])
                summaries[team_id] = latest_entry[1]['data']
            else:
                summaries[team_id] = {'error': 'No injury data available'}
        
        return summaries
    
    async def get_weather_alerts(self, games: List[Game]) -> List[dict]:
        """Get weather alerts for games with significant weather impact."""
        alerts = []
        
        for game in games:
            if game.sport in {Sport.MLB, Sport.NFL}:
                cache_key = f"weather_{game.id}_{game.scheduled_time.date()}"
                
                if cache_key in self.research_cache:
                    weather_data = self.research_cache[cache_key]['data']
                    
                    # Check if weather has significant impact
                    if (weather_data.get('conditions', {}).get('impact_score', 0) > 5 or
                        weather_data.get('confidence', 0) > 0.8):
                        
                        alerts.append({
                            'game_id': str(game.id),
                            'sport': game.sport.value,
                            'impact_score': weather_data.get('conditions', {}).get('impact_score'),
                            'conditions': weather_data.get('conditions', {}).get('conditions'),
                            'recommendations': weather_data.get('betting_recommendations'),
                            'confidence': weather_data.get('confidence')
                        })
        
        return alerts
    
    def clear_cache(self, older_than_hours: int = 24):
        """Clear old cache entries."""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        
        keys_to_remove = [
            key for key, data in self.research_cache.items()
            if data['timestamp'] < cutoff_time
        ]
        
        for key in keys_to_remove:
            del self.research_cache[key]
    
    async def close(self):
        """Clean up resources."""
        await self.injury_tool.close()
        await self.weather_tool.close()