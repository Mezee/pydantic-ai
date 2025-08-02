"""Sample data fixtures for testing."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import List
from uuid import uuid4

from verpix.models import (
    Sport, Team, Game, GameStatus, Odds, OddsType,
    Pick, PickType, PickStatus, ConfidenceLevel,
    WeatherConditions, InjuryReport, SystemMetrics
)


def create_sample_teams() -> List[Team]:
    """Create sample teams for testing."""
    return [
        # MLB Teams
        Team(
            name="New York Yankees",
            abbreviation="NYY",
            sport=Sport.MLB,
            city="New York",
            conference="American League",
            division="AL East"
        ),
        Team(
            name="Boston Red Sox",
            abbreviation="BOS", 
            sport=Sport.MLB,
            city="Boston",
            conference="American League",
            division="AL East"
        ),
        Team(
            name="Los Angeles Dodgers",
            abbreviation="LAD",
            sport=Sport.MLB,
            city="Los Angeles",
            conference="National League",
            division="NL West"
        ),
        
        # NBA Teams
        Team(
            name="Los Angeles Lakers",
            abbreviation="LAL",
            sport=Sport.NBA,
            city="Los Angeles",
            conference="Western Conference",
            division="Pacific"
        ),
        Team(
            name="Boston Celtics",
            abbreviation="BOS",
            sport=Sport.NBA,
            city="Boston", 
            conference="Eastern Conference",
            division="Atlantic"
        ),
        
        # NFL Teams
        Team(
            name="Kansas City Chiefs",
            abbreviation="KC",
            sport=Sport.NFL,
            city="Kansas City",
            conference="AFC",
            division="West"
        ),
        Team(
            name="Buffalo Bills", 
            abbreviation="BUF",
            sport=Sport.NFL,
            city="Buffalo",
            conference="AFC",
            division="East"
        )
    ]


def create_sample_games(teams: List[Team]) -> List[Game]:
    """Create sample games for testing."""
    games = []
    
    # MLB Game
    yankees = next(t for t in teams if t.name == "New York Yankees")
    red_sox = next(t for t in teams if t.name == "Boston Red Sox")
    
    games.append(Game(
        sport=Sport.MLB,
        home_team_id=yankees.id,
        away_team_id=red_sox.id,
        scheduled_time=datetime.now() + timedelta(hours=2),
        season="2024",
        venue="Yankee Stadium"
    ))
    
    # NBA Game
    lakers = next(t for t in teams if t.name == "Los Angeles Lakers")
    celtics = next(t for t in teams if t.name == "Boston Celtics")
    
    games.append(Game(
        sport=Sport.NBA,
        home_team_id=lakers.id,
        away_team_id=celtics.id,
        scheduled_time=datetime.now() + timedelta(hours=4),
        season="2023-24",
        venue="Crypto.com Arena"
    ))
    
    # NFL Game
    chiefs = next(t for t in teams if t.name == "Kansas City Chiefs")
    bills = next(t for t in teams if t.name == "Buffalo Bills")
    
    games.append(Game(
        sport=Sport.NFL,
        home_team_id=chiefs.id,
        away_team_id=bills.id,
        scheduled_time=datetime.now() + timedelta(days=1),
        season="2024",
        week=10,
        venue="Arrowhead Stadium"
    ))
    
    return games


def create_sample_odds(games: List[Game]) -> List[Odds]:
    """Create sample odds for testing."""
    odds = []
    
    for game in games:
        # Moneyline odds
        odds.append(Odds(
            game_id=game.id,
            bookmaker="FanDuel",
            odds_type=OddsType.MONEYLINE,
            home_odds=Decimal("-150"),
            away_odds=Decimal("130")
        ))
        
        # Spread odds
        odds.append(Odds(
            game_id=game.id,
            bookmaker="DraftKings",
            odds_type=OddsType.SPREAD,
            home_odds=Decimal("-110"),
            away_odds=Decimal("-110"),
            spread_home=Decimal("-2.5"),
            spread_away=Decimal("2.5")
        ))
        
        # Totals odds
        total_points = {
            Sport.MLB: Decimal("8.5"),
            Sport.NBA: Decimal("225.5"),
            Sport.NFL: Decimal("47.5")
        }
        
        odds.append(Odds(
            game_id=game.id,
            bookmaker="BetMGM",
            odds_type=OddsType.TOTALS,
            over_odds=Decimal("-105"),
            under_odds=Decimal("-115"),
            total_points=total_points.get(game.sport, Decimal("50.0"))
        ))
    
    return odds


def create_sample_picks(games: List[Game]) -> List[Pick]:
    """Create sample picks for testing."""
    picks = []
    
    for i, game in enumerate(games):
        # Moneyline pick
        picks.append(Pick(
            game_id=game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="Home Team" if i % 2 == 0 else "Away Team",
            confidence_percentage=85.5,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning=f"Strong analytical edge based on recent performance and matchup analysis. Game ID: {game.id}",
            recommended_odds=Decimal("-150"),
            best_bookmaker="FanDuel"
        ))
        
        # Totals pick
        picks.append(Pick(
            game_id=game.id,
            pick_type=PickType.TOTALS,
            pick_value="Over" if i % 2 == 0 else "Under",
            confidence_percentage=72.0,
            confidence_level=ConfidenceLevel.MEDIUM,
            reasoning=f"Weather and pace factors favor {'higher' if i % 2 == 0 else 'lower'} scoring. Game ID: {game.id}",
            recommended_odds=Decimal("-105"),
            best_bookmaker="BetMGM"
        ))
        
        # High confidence pick
        if i == 0:
            picks.append(Pick(
                game_id=game.id,
                pick_type=PickType.SPREAD,
                pick_value="Home Team -2.5",
                confidence_percentage=93.5,
                confidence_level=ConfidenceLevel.VERY_HIGH,
                reasoning="Exceptional value opportunity with multiple supporting factors including key injuries to away team.",
                recommended_odds=Decimal("-110"),
                best_bookmaker="DraftKings"
            ))
    
    return picks


def create_sample_weather_conditions() -> List[WeatherConditions]:
    """Create sample weather conditions for testing."""
    return [
        # Perfect conditions
        WeatherConditions(
            temperature=75.0,
            humidity=55.0,
            wind_speed=5.0,
            wind_direction="SW",
            precipitation=0.0,
            conditions="Clear",
            impact_score=1.0
        ),
        
        # Challenging conditions
        WeatherConditions(
            temperature=42.0,
            humidity=80.0,
            wind_speed=18.0,
            wind_direction="NW",
            precipitation=0.2,
            conditions="Cold and Windy",
            impact_score=6.5
        ),
        
        # Severe conditions
        WeatherConditions(
            temperature=28.0,
            humidity=90.0, 
            wind_speed=25.0,
            wind_direction="N",
            precipitation=1.5,
            conditions="Snow Storm",
            impact_score=9.0
        )
    ]


def create_sample_injury_reports(teams: List[Team]) -> List[InjuryReport]:
    """Create sample injury reports for testing."""
    injury_reports = []
    
    for team in teams:
        if team.sport == Sport.NFL:
            injury_reports.extend([
                InjuryReport(
                    player_name="Star Quarterback",
                    team_id=team.id,
                    injury_type="Shoulder",
                    status="Questionable",
                    impact_level="High",
                    last_updated=datetime.now()
                ),
                InjuryReport(
                    player_name="Running Back",
                    team_id=team.id,
                    injury_type="Hamstring",
                    status="Probable",
                    impact_level="Medium",
                    last_updated=datetime.now()
                )
            ])
        elif team.sport == Sport.NBA:
            injury_reports.append(
                InjuryReport(
                    player_name="Point Guard",
                    team_id=team.id,
                    injury_type="Ankle",
                    status="Day-to-Day",
                    impact_level="Medium",
                    last_updated=datetime.now()
                )
            )
        elif team.sport == Sport.MLB:
            injury_reports.append(
                InjuryReport(
                    player_name="Starting Pitcher",
                    team_id=team.id,
                    injury_type="Elbow",
                    status="Out",
                    impact_level="High",
                    last_updated=datetime.now()
                )
            )
    
    return injury_reports


def create_sample_system_metrics() -> SystemMetrics:
    """Create sample system metrics for testing."""
    return SystemMetrics(
        total_picks=150,
        wins=98,
        losses=45,
        pushes=7,
        win_rate=65.3,
        average_confidence=82.7,
        picks_by_sport={
            Sport.MLB: 60,
            Sport.NBA: 45,
            Sport.NFL: 45
        },
        picks_by_confidence={
            ConfidenceLevel.MEDIUM: 30,
            ConfidenceLevel.HIGH: 90,
            ConfidenceLevel.VERY_HIGH: 30
        },
        best_performing_bookmaker="FanDuel"
    )


def create_complete_sample_dataset():
    """Create a complete sample dataset for testing."""
    teams = create_sample_teams()
    games = create_sample_games(teams)
    odds = create_sample_odds(games)
    picks = create_sample_picks(games)
    weather_conditions = create_sample_weather_conditions()
    injury_reports = create_sample_injury_reports(teams)
    metrics = create_sample_system_metrics()
    
    return {
        'teams': teams,
        'games': games,
        'odds': odds,
        'picks': picks,
        'weather_conditions': weather_conditions,
        'injury_reports': injury_reports,
        'metrics': metrics
    }


def create_resolved_picks(games: List[Game]) -> List[Pick]:
    """Create sample resolved picks for testing."""
    resolved_picks = []
    
    for i, game in enumerate(games):
        # Set game as completed with scores
        game.status = GameStatus.COMPLETED
        game.home_score = 5 if game.sport == Sport.MLB else 110 if game.sport == Sport.NBA else 24
        game.away_score = 3 if game.sport == Sport.MLB else 108 if game.sport == Sport.NBA else 21
        
        # Create won pick
        pick_won = Pick(
            game_id=game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="Home Team",
            confidence_percentage=85.0,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning="Correctly predicted home team victory",
            status=PickStatus.WON,
            resolved_at=datetime.now()
        )
        
        # Create lost pick
        pick_lost = Pick(
            game_id=game.id,
            pick_type=PickType.TOTALS,
            pick_value="Under",
            confidence_percentage=75.0,
            confidence_level=ConfidenceLevel.MEDIUM,
            reasoning="Under bet lost due to high scoring",
            status=PickStatus.LOST,
            resolved_at=datetime.now()
        )
        
        resolved_picks.extend([pick_won, pick_lost])
    
    return resolved_picks