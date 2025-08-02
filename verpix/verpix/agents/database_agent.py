"""Database Agent - Manages all data persistence operations."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from ..models import Game, Team, Odds, Pick, PickStatus, SystemMetrics, Sport
from ..tools import DatabaseTool


class DatabaseAgent:
    """Agent responsible for all database operations and data management."""
    
    def __init__(self, database_url: str):
        self.db_tool = DatabaseTool(database_url)
        self.initialized = False
    
    async def initialize(self):
        """Initialize database connection and create tables."""
        if not self.initialized:
            await self.db_tool.init_pool()
            await self.db_tool.create_tables()
            self.initialized = True
    
    async def store_daily_data(self, collected_data: Dict[Sport, dict]) -> Dict[Sport, dict]:
        """Store daily collected data for all sports."""
        storage_results = {}
        
        for sport, data in collected_data.items():
            if data.get('success', False):
                try:
                    result = await self._store_sport_data(
                        sport,
                        data['games'],
                        data['teams'], 
                        data['odds']
                    )
                    storage_results[sport] = result
                except Exception as e:
                    storage_results[sport] = {
                        'success': False,
                        'error': str(e),
                        'games_stored': 0,
                        'teams_stored': 0,
                        'odds_stored': 0
                    }
            else:
                storage_results[sport] = {
                    'success': False,
                    'error': data.get('error', 'Unknown error'),
                    'games_stored': 0,
                    'teams_stored': 0,
                    'odds_stored': 0
                }
        
        return storage_results
    
    async def _store_sport_data(
        self, 
        sport: Sport, 
        games: List[Game], 
        teams: List[Team], 
        odds: List[Odds]
    ) -> dict:
        """Store data for a specific sport."""
        # Store teams first (required for foreign key constraints)
        teams_stored = 0
        for team in teams:
            if await self.db_tool.store_team(team):
                teams_stored += 1
        
        # Store games
        games_stored = 0
        for game in games:
            if await self.db_tool.store_game(game):
                games_stored += 1
        
        # Store odds
        odds_stored = 0
        for odds_entry in odds:
            if await self.db_tool.store_odds(odds_entry):
                odds_stored += 1
        
        return {
            'success': True,
            'games_stored': games_stored,
            'teams_stored': teams_stored,
            'odds_stored': odds_stored,
            'total_games': len(games),
            'total_teams': len(teams),
            'total_odds': len(odds),
            'timestamp': datetime.now()
        }
    
    async def store_analysis_results(self, picks: List[Pick]) -> Dict[str, int]:
        """Store AI analysis results (picks)."""
        picks_stored = 0
        failed_picks = 0
        
        for pick in picks:
            if await self.db_tool.store_pick(pick):
                picks_stored += 1
            else:
                failed_picks += 1
        
        return {
            'picks_stored': picks_stored,
            'failed_picks': failed_picks,
            'total_picks': len(picks)
        }
    
    async def get_games_for_analysis(self, date: datetime, sport: Optional[Sport] = None) -> List[Game]:
        """Get games scheduled for analysis on a specific date."""
        return await self.db_tool.get_games_by_date(date, sport)
    
    async def check_and_resolve_completed_games(self) -> Dict[str, int]:
        """Check for completed games and resolve their picks."""
        completed_games = await self.db_tool.get_completed_games_without_results()
        resolved_picks = 0
        resolution_errors = 0
        
        for game in completed_games:
            try:
                picks = await self.db_tool.get_picks_for_game(game.id)
                
                for pick in picks:
                    if pick.status == PickStatus.PENDING:
                        # Resolve the pick based on game outcome
                        pick_result = self._determine_pick_result(pick, game)
                        
                        if await self.db_tool.resolve_pick(
                            pick.id, 
                            pick_result['status'], 
                            pick_result['data']
                        ):
                            resolved_picks += 1
                        else:
                            resolution_errors += 1
                            
            except Exception as e:
                print(f"Error resolving picks for game {game.id}: {e}")
                resolution_errors += 1
        
        return {
            'completed_games_checked': len(completed_games),
            'picks_resolved': resolved_picks,
            'resolution_errors': resolution_errors
        }
    
    def _determine_pick_result(self, pick: Pick, game: Game) -> dict:
        """Determine if a pick won, lost, or pushed based on game outcome."""
        if game.home_score is None or game.away_score is None:
            return {'status': PickStatus.CANCELLED, 'data': {'reason': 'Game incomplete'}}
        
        result_data = {
            'home_score': game.home_score,
            'away_score': game.away_score,
            'total_score': game.home_score + game.away_score
        }
        
        if pick.pick_type.value == 'moneyline':
            # Determine winner
            if game.home_score > game.away_score:
                winner = 'home'
            elif game.away_score > game.home_score:
                winner = 'away'
            else:
                return {'status': PickStatus.PUSH, 'data': result_data}
            
            # Check if pick matches winner
            pick_team = pick.pick_value.lower()
            if ('home' in pick_team and winner == 'home') or ('away' in pick_team and winner == 'away'):
                return {'status': PickStatus.WON, 'data': result_data}
            else:
                return {'status': PickStatus.LOST, 'data': result_data}
        
        elif pick.pick_type.value in ['totals', 'over', 'under']:
            total_points = game.home_score + game.away_score
            
            # For simplified resolution, assume standard totals
            # In production, you'd need to store the actual total from the pick
            expected_total = 220.5  # Default NBA total for demo
            
            if pick.pick_value.lower() == 'over':
                if total_points > expected_total:
                    return {'status': PickStatus.WON, 'data': result_data}
                elif total_points == expected_total:
                    return {'status': PickStatus.PUSH, 'data': result_data}
                else:
                    return {'status': PickStatus.LOST, 'data': result_data}
            else:  # under
                if total_points < expected_total:
                    return {'status': PickStatus.WON, 'data': result_data}
                elif total_points == expected_total:
                    return {'status': PickStatus.PUSH, 'data': result_data}
                else:
                    return {'status': PickStatus.LOST, 'data': result_data}
        
        elif pick.pick_type.value == 'spread':
            # Simplified spread resolution
            # In production, you'd need to store the actual spread from the pick
            point_difference = abs(game.home_score - game.away_score)
            assumed_spread = 3.5  # Demo spread
            
            if point_difference > assumed_spread:
                return {'status': PickStatus.WON, 'data': result_data}
            elif point_difference == assumed_spread:
                return {'status': PickStatus.PUSH, 'data': result_data}
            else:
                return {'status': PickStatus.LOST, 'data': result_data}
        
        # Default to push if unable to determine
        return {'status': PickStatus.PUSH, 'data': result_data}
    
    async def get_recent_picks(self, limit: int = 50) -> List[Pick]:
        """Get recent picks for analysis and reporting."""
        # This would be implemented with a database query
        # For now, return empty list
        return []
    
    async def get_performance_metrics(self) -> SystemMetrics:
        """Get comprehensive system performance metrics."""
        return await self.db_tool.get_system_metrics()
    
    async def update_game_scores(self, game_id: UUID, home_score: int, away_score: int) -> bool:
        """Update game with final scores."""
        return await self.db_tool.update_game_result(game_id, home_score, away_score)
    
    async def get_confirmed_games(self, date: datetime, sport: Sport) -> List[Game]:
        """Get confirmed games for a specific date and sport."""
        games = await self.db_tool.get_games_by_date(date, sport)
        # Filter for confirmed games (those with odds data)
        confirmed_games = []
        
        for game in games:
            # Check if game has associated odds (indicating it's confirmed)
            # This would require a database query in production
            confirmed_games.append(game)
        
        return confirmed_games
    
    async def cleanup_old_data(self, days_to_keep: int = 90) -> dict:
        """Clean up old data to maintain database performance."""
        # This would implement data retention policies
        # For now, return a mock result
        return {
            'old_games_removed': 0,
            'old_odds_removed': 0,
            'old_picks_removed': 0
        }
    
    async def get_database_health(self) -> dict:
        """Check database health and connection status."""
        try:
            # Simple health check - get metrics
            metrics = await self.get_performance_metrics()
            return {
                'status': 'healthy',
                'total_picks': metrics.total_picks,
                'last_check': datetime.now()
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'last_check': datetime.now()
            }
    
    async def close(self):
        """Clean up database connections."""
        if self.initialized:
            await self.db_tool.close_pool()
            self.initialized = False