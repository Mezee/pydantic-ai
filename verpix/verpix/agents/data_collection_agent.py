"""Data Collection Agent - Integrates with The Odds API for real-time data."""

import asyncio
from datetime import datetime
from typing import List, Optional

from ..models import Sport, Game, Team, Odds
from ..tools import OddsAPITool


class DataCollectionAgent:
    """Agent responsible for collecting real-time sports data and odds."""
    
    def __init__(self, odds_api_key: str, demo_mode: bool = False):
        self.odds_tool = OddsAPITool(odds_api_key, demo_mode)
        self.last_update = {}  # Track last update time by sport
    
    async def collect_daily_data(self, sports: List[Sport], target_date: Optional[datetime] = None) -> dict:
        """Collect comprehensive daily data for specified sports."""
        results = {}
        
        tasks = []
        for sport in sports:
            task = asyncio.create_task(self._collect_sport_data(sport, target_date))
            tasks.append((sport, task))
        
        # Wait for all data collection tasks to complete
        for sport, task in tasks:
            try:
                data = await task
                results[sport] = data
                self.last_update[sport] = datetime.now()
            except Exception as e:
                results[sport] = {
                    'error': str(e),
                    'games': [],
                    'odds': [],
                    'teams': []
                }
        
        return results
    
    async def _collect_sport_data(self, sport: Sport, target_date: Optional[datetime] = None) -> dict:
        """Collect data for a specific sport."""
        try:
            # Fetch games and odds
            api_response = await self.odds_tool.fetch_games_and_odds(sport, target_date)
            
            return {
                'games': api_response.games,
                'odds': api_response.odds,
                'teams': api_response.teams,
                'success': True,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            raise Exception(f"Failed to collect {sport.value} data: {str(e)}")
    
    async def get_live_odds_update(self, sport: Sport, game_ids: Optional[List[str]] = None) -> List[Odds]:
        """Get live odds updates for specific games."""
        try:
            api_response = await self.odds_tool.fetch_games_and_odds(sport)
            
            if game_ids:
                # Filter to specific games
                relevant_odds = []
                for odds in api_response.odds:
                    if str(odds.game_id) in game_ids:
                        relevant_odds.append(odds)
                return relevant_odds
            
            return api_response.odds
            
        except Exception as e:
            print(f"Error getting live odds update: {e}")
            return []
    
    async def verify_data_freshness(self, sport: Sport, max_age_minutes: int = 30) -> bool:
        """Verify that collected data is fresh enough for analysis."""
        if sport not in self.last_update:
            return False
        
        age = datetime.now() - self.last_update[sport]
        return age.total_seconds() / 60 <= max_age_minutes
    
    async def get_best_odds_for_pick(self, game_id: str, pick_type: str) -> Optional[dict]:
        """Find the best odds across all bookmakers for a specific pick type."""
        try:
            # This would fetch fresh odds for the specific game
            # For now, return a mock structure
            return {
                'bookmaker': 'FanDuel',
                'odds': -110,
                'last_updated': datetime.now()
            }
        except Exception as e:
            print(f"Error finding best odds: {e}")
            return None
    
    async def close(self):
        """Clean up resources."""
        await self.odds_tool.close()