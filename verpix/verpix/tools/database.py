"""Database tool for managing all data persistence operations."""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

import asyncpg
from pydantic import BaseModel

from ..models import Game, GameStatus, Odds, Pick, PickStatus, Team, SystemMetrics, Sport


class DatabaseTool:
    """Tool for handling all database operations."""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None
    
    async def init_pool(self):
        """Initialize database connection pool."""
        self.pool = await asyncpg.create_pool(
            self.database_url,
            min_size=5,
            max_size=20,
            command_timeout=60
        )
    
    async def close_pool(self):
        """Close database connection pool."""
        if self.pool:
            await self.pool.close()
    
    async def create_tables(self):
        """Create all necessary database tables."""
        async with self.pool.acquire() as conn:
            # Games table (matches Neon schema)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    id SERIAL PRIMARY KEY,
                    game_id VARCHAR(255) UNIQUE NOT NULL,
                    sport VARCHAR(20) NOT NULL,
                    home_team VARCHAR(100) NOT NULL,
                    away_team VARCHAR(100) NOT NULL,
                    commence_time TIMESTAMP NOT NULL,
                    status VARCHAR(20) DEFAULT 'scheduled',
                    home_score INTEGER,
                    away_score INTEGER,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Picks table (matches Neon schema)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS picks (
                    id SERIAL PRIMARY KEY,
                    game_id VARCHAR(255) NOT NULL,
                    sport VARCHAR(20) NOT NULL,
                    pick_type VARCHAR(20) NOT NULL,
                    pick_description TEXT NOT NULL,
                    confidence_score INTEGER NOT NULL,
                    best_bookmaker VARCHAR(50) NOT NULL,
                    odds VARCHAR(20) NOT NULL,
                    reasoning TEXT,
                    result VARCHAR(10),
                    actual_score VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP
                )
            """)
            
            # Teams table (updated for integer IDs)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS teams (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    abbreviation VARCHAR(5) NOT NULL,
                    sport VARCHAR(20) NOT NULL,
                    city VARCHAR(50),
                    conference VARCHAR(50),
                    division VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(name, sport)
                )
            """)
            
            # Odds table (updated for new schema)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS odds (
                    id SERIAL PRIMARY KEY,
                    game_id VARCHAR(255) NOT NULL,
                    bookmaker VARCHAR(50) NOT NULL,
                    odds_type VARCHAR(20) NOT NULL,
                    home_odds DECIMAL(8,2),
                    away_odds DECIMAL(8,2),
                    over_odds DECIMAL(8,2),
                    under_odds DECIMAL(8,2),
                    spread_home DECIMAL(5,1),
                    spread_away DECIMAL(5,1),
                    total_points DECIMAL(5,1),
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Injury reports table (updated for integer IDs)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS injury_reports (
                    id SERIAL PRIMARY KEY,
                    player_name VARCHAR(100) NOT NULL,
                    team_id INTEGER REFERENCES teams(id),
                    injury_type VARCHAR(50) NOT NULL,
                    status VARCHAR(20) NOT NULL,
                    impact_level VARCHAR(10) NOT NULL,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # System logs table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    level VARCHAR(10) NOT NULL,
                    component VARCHAR(50) NOT NULL,
                    message TEXT NOT NULL,
                    details JSONB
                )
            """)
            
            # Performance metrics table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id SERIAL PRIMARY KEY,
                    date TIMESTAMP NOT NULL,
                    sport VARCHAR(20),
                    total_picks INTEGER DEFAULT 0,
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    pushes INTEGER DEFAULT 0,
                    win_rate DECIMAL(5,2) DEFAULT 0.0,
                    average_confidence DECIMAL(5,2) DEFAULT 0.0,
                    metrics_data JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Notification logs table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS notification_logs (
                    id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notification_type VARCHAR(50) NOT NULL,
                    channel VARCHAR(20) NOT NULL,
                    recipient VARCHAR(100),
                    message_id VARCHAR(100),
                    success BOOLEAN NOT NULL,
                    error_message TEXT,
                    notification_data JSONB
                )
            """)
            
            # Create indexes for better performance
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_games_status ON games(status)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_games_commence_time ON games(commence_time)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_games_game_id ON games(game_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_picks_game_id ON picks(game_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_picks_sport ON picks(sport)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_picks_result ON picks(result)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_picks_created_at ON picks(created_at)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_odds_game_id ON odds(game_id)")
    
    async def store_team(self, team: Team) -> bool:
        """Store a team in the database."""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO teams (id, name, abbreviation, sport, city, conference, division)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (name, sport) DO UPDATE SET
                        abbreviation = EXCLUDED.abbreviation,
                        city = EXCLUDED.city,
                        conference = EXCLUDED.conference,
                        division = EXCLUDED.division
                """, team.id, team.name, team.abbreviation, team.sport.value, 
                team.city, team.conference, team.division)
                return True
            except Exception as e:
                print(f"Error storing team: {e}")
                return False
    
    async def store_game(self, game: Game) -> bool:
        """Store a game in the database."""
        async with self.pool.acquire() as conn:
            try:
                weather_json = game.weather.dict() if game.weather else None
                
                await conn.execute("""
                    INSERT INTO games (id, sport, home_team_id, away_team_id, scheduled_time, 
                                     status, home_score, away_score, season, week, venue, weather_data)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (id) DO UPDATE SET
                        status = EXCLUDED.status,
                        home_score = EXCLUDED.home_score,
                        away_score = EXCLUDED.away_score,
                        weather_data = EXCLUDED.weather_data,
                        updated_at = NOW()
                """, game.id, game.sport.value, game.home_team_id, game.away_team_id,
                game.scheduled_time, game.status.value, game.home_score, game.away_score,
                game.season, game.week, game.venue, weather_json)
                return True
            except Exception as e:
                print(f"Error storing game: {e}")
                return False
    
    async def store_odds(self, odds: Odds) -> bool:
        """Store odds in the database."""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO odds (id, game_id, bookmaker, odds_type, home_odds, away_odds,
                                    over_odds, under_odds, spread_home, spread_away, total_points)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """, odds.id, odds.game_id, odds.bookmaker, odds.odds_type.value,
                odds.home_odds, odds.away_odds, odds.over_odds, odds.under_odds,
                odds.spread_home, odds.spread_away, odds.total_points)
                return True
            except Exception as e:
                print(f"Error storing odds: {e}")
                return False
    
    async def store_pick(self, pick: Pick) -> bool:
        """Store a pick in the database."""
        async with self.pool.acquire() as conn:
            try:
                result_json = pick.result.dict() if pick.result else None
                
                await conn.execute("""
                    INSERT INTO picks (id, game_id, pick_type, pick_value, confidence_percentage,
                                     confidence_level, reasoning, recommended_odds, best_bookmaker,
                                     status, result_data, resolved_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (id) DO UPDATE SET
                        status = EXCLUDED.status,
                        result_data = EXCLUDED.result_data,
                        resolved_at = EXCLUDED.resolved_at
                """, pick.id, pick.game_id, pick.pick_type.value, pick.pick_value,
                pick.confidence_percentage, pick.confidence_level.value, pick.reasoning,
                pick.recommended_odds, pick.best_bookmaker, pick.status.value,
                result_json, pick.resolved_at)
                return True
            except Exception as e:
                print(f"Error storing pick: {e}")
                return False
    
    async def get_games_by_date(self, date: datetime, sport: Optional[Sport] = None) -> List[Game]:
        """Get games for a specific date."""
        async with self.pool.acquire() as conn:
            if sport:
                rows = await conn.fetch("""
                    SELECT g.*, ht.name as home_team_name, at.name as away_team_name
                    FROM games g
                    JOIN teams ht ON g.home_team_id = ht.id
                    JOIN teams at ON g.away_team_id = at.id
                    WHERE DATE(g.scheduled_time) = DATE($1) AND g.sport = $2
                    ORDER BY g.scheduled_time
                """, date, sport.value)
            else:
                rows = await conn.fetch("""
                    SELECT g.*, ht.name as home_team_name, at.name as away_team_name
                    FROM games g
                    JOIN teams ht ON g.home_team_id = ht.id
                    JOIN teams at ON g.away_team_id = at.id
                    WHERE DATE(g.scheduled_time) = DATE($1)
                    ORDER BY g.scheduled_time
                """, date)
            
            games = []
            for row in rows:
                game = Game(
                    id=row['id'],
                    sport=Sport(row['sport']),
                    home_team_id=row['home_team_id'],
                    away_team_id=row['away_team_id'],
                    scheduled_time=row['scheduled_time'],
                    status=GameStatus(row['status']),
                    home_score=row['home_score'],
                    away_score=row['away_score'],
                    season=row['season'],
                    week=row['week'],
                    venue=row['venue']
                )
                games.append(game)
            
            return games
    
    async def get_completed_games_without_results(self) -> List[Game]:
        """Get completed games that haven't had their picks resolved."""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT DISTINCT g.id, g.sport, g.home_team_id, g.away_team_id, 
                       g.scheduled_time, g.status, g.home_score, g.away_score,
                       g.season, g.week, g.venue
                FROM games g
                JOIN picks p ON g.id = p.game_id
                WHERE g.status = 'completed' 
                AND g.home_score IS NOT NULL 
                AND g.away_score IS NOT NULL
                AND p.status = 'pending'
            """)
            
            games = []
            for row in rows:
                game = Game(
                    id=row['id'],
                    sport=Sport(row['sport']),
                    home_team_id=row['home_team_id'],
                    away_team_id=row['away_team_id'],
                    scheduled_time=row['scheduled_time'],
                    status=GameStatus(row['status']),
                    home_score=row['home_score'],
                    away_score=row['away_score'],
                    season=row['season'],
                    week=row['week'],
                    venue=row['venue']
                )
                games.append(game)
            
            return games
    
    async def get_picks_for_game(self, game_id: UUID) -> List[Pick]:
        """Get all picks for a specific game."""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT * FROM picks WHERE game_id = $1
            """, game_id)
            
            picks = []
            for row in rows:
                pick = Pick(
                    id=row['id'],
                    game_id=row['game_id'],
                    pick_type=row['pick_type'],
                    pick_value=row['pick_value'],
                    confidence_percentage=float(row['confidence_percentage']),
                    confidence_level=row['confidence_level'],
                    reasoning=row['reasoning'],
                    recommended_odds=row['recommended_odds'],
                    best_bookmaker=row['best_bookmaker'],
                    status=PickStatus(row['status']),
                    created_at=row['created_at'],
                    resolved_at=row['resolved_at']
                )
                picks.append(pick)
            
            return picks
    
    async def update_game_result(self, game_id: UUID, home_score: int, away_score: int) -> bool:
        """Update game with final scores."""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    UPDATE games 
                    SET home_score = $1, away_score = $2, status = 'completed', updated_at = NOW()
                    WHERE id = $3
                """, home_score, away_score, game_id)
                return True
            except Exception as e:
                print(f"Error updating game result: {e}")
                return False
    
    async def resolve_pick(self, pick_id: UUID, status: PickStatus, result_data: Optional[Dict] = None) -> bool:
        """Resolve a pick with win/loss/push status."""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    UPDATE picks 
                    SET status = $1, result_data = $2, resolved_at = NOW()
                    WHERE id = $3
                """, status.value, result_data, pick_id)
                return True
            except Exception as e:
                print(f"Error resolving pick: {e}")
                return False
    
    async def get_system_metrics(self) -> SystemMetrics:
        """Get overall system performance metrics."""
        async with self.pool.acquire() as conn:
            # Get basic counts
            total_picks = await conn.fetchval("SELECT COUNT(*) FROM picks WHERE status != 'pending'")
            wins = await conn.fetchval("SELECT COUNT(*) FROM picks WHERE status = 'won'")
            losses = await conn.fetchval("SELECT COUNT(*) FROM picks WHERE status = 'lost'")
            pushes = await conn.fetchval("SELECT COUNT(*) FROM picks WHERE status = 'push'")
            
            # Calculate win rate
            win_rate = (wins / total_picks * 100) if total_picks > 0 else 0.0
            
            # Get average confidence
            avg_confidence = await conn.fetchval("""
                SELECT AVG(confidence_percentage) FROM picks WHERE status != 'pending'
            """) or 0.0
            
            # Get picks by sport
            sport_counts = await conn.fetch("""
                SELECT g.sport, COUNT(*) as count
                FROM picks p
                JOIN games g ON p.game_id = g.id
                WHERE p.status != 'pending'
                GROUP BY g.sport
            """)
            picks_by_sport = {Sport(row['sport']): row['count'] for row in sport_counts}
            
            # Get picks by confidence level
            confidence_counts = await conn.fetch("""
                SELECT confidence_level, COUNT(*) as count
                FROM picks
                WHERE status != 'pending'
                GROUP BY confidence_level
            """)
            picks_by_confidence = {row['confidence_level']: row['count'] for row in confidence_counts}
            
            return SystemMetrics(
                total_picks=total_picks or 0,
                wins=wins or 0,
                losses=losses or 0,
                pushes=pushes or 0,
                win_rate=float(win_rate),
                average_confidence=float(avg_confidence),
                picks_by_sport=picks_by_sport,
                picks_by_confidence=picks_by_confidence
            )