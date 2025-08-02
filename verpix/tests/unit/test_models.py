"""Unit tests for Verpix data models."""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal

from verpix.models import (
    Sport, Team, Game, GameStatus, Odds, OddsType, 
    Pick, PickType, PickStatus, ConfidenceLevel,
    WeatherConditions, InjuryReport, AnalysisRequest, SystemMetrics
)


class TestTeam:
    """Test Team model."""
    
    def test_team_creation(self):
        """Test creating a team."""
        team = Team(
            name="New York Yankees",
            abbreviation="NYY", 
            sport=Sport.MLB,
            city="New York"
        )
        
        assert team.name == "New York Yankees"
        assert team.abbreviation == "NYY"
        assert team.sport == Sport.MLB
        assert team.city == "New York"
        assert team.id is not None
    
    def test_team_validation(self):
        """Test team validation."""
        # Valid team
        team = Team(name="Yankees", abbreviation="NYY", sport=Sport.MLB)
        assert team.name == "Yankees"
        
        # Test name length validation
        with pytest.raises(ValueError):
            Team(name="", abbreviation="NYY", sport=Sport.MLB)
    
    def test_team_string_stripping(self):
        """Test that team names are stripped of whitespace."""
        team = Team(name="  Yankees  ", abbreviation=" NYY ", sport=Sport.MLB)
        assert team.name == "Yankees"
        assert team.abbreviation == "NYY"


class TestGame:
    """Test Game model."""
    
    def test_game_creation(self, sample_team):
        """Test creating a game."""
        away_team = Team(name="Red Sox", abbreviation="BOS", sport=Sport.MLB)
        
        scheduled_time = datetime.now() + timedelta(hours=2)
        game = Game(
            sport=Sport.MLB,
            home_team_id=sample_team.id,
            away_team_id=away_team.id,
            scheduled_time=scheduled_time,
            season="2024"
        )
        
        assert game.sport == Sport.MLB
        assert game.home_team_id == sample_team.id
        assert game.away_team_id == away_team.id
        assert game.scheduled_time == scheduled_time
        assert game.status == GameStatus.SCHEDULED
        assert game.season == "2024"
    
    def test_game_scheduled_time_validation(self, sample_team):
        """Test game scheduled time validation."""
        away_team = Team(name="Red Sox", abbreviation="BOS", sport=Sport.MLB)
        
        # Past time should raise validation error
        past_time = datetime.now() - timedelta(hours=1)
        
        with pytest.raises(ValueError, match="Scheduled time cannot be in the past"):
            Game(
                sport=Sport.MLB,
                home_team_id=sample_team.id,
                away_team_id=away_team.id,
                scheduled_time=past_time,
                season="2024"
            )


class TestOdds:
    """Test Odds model."""
    
    def test_odds_creation(self, sample_game):
        """Test creating odds."""
        odds = Odds(
            game_id=sample_game.id,
            bookmaker="FanDuel",
            odds_type=OddsType.MONEYLINE,
            home_odds=Decimal("-150"),
            away_odds=Decimal("130")
        )
        
        assert odds.game_id == sample_game.id
        assert odds.bookmaker == "FanDuel"
        assert odds.odds_type == OddsType.MONEYLINE
        assert odds.home_odds == Decimal("-150")
        assert odds.away_odds == Decimal("130")
    
    def test_odds_validation(self, sample_game):
        """Test odds validation."""
        # Zero odds should raise validation error
        with pytest.raises(ValueError, match="Odds cannot be zero"):
            Odds(
                game_id=sample_game.id,
                bookmaker="FanDuel",
                odds_type=OddsType.MONEYLINE,
                home_odds=Decimal("0"),
                away_odds=Decimal("130")
            )


class TestPick:
    """Test Pick model."""
    
    def test_pick_creation(self, sample_game):
        """Test creating a pick."""
        pick = Pick(
            game_id=sample_game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="New York Yankees",
            confidence_percentage=85.5,
            reasoning="Strong offensive performance against this pitcher.",
            best_bookmaker="FanDuel"
        )
        
        assert pick.game_id == sample_game.id
        assert pick.pick_type == PickType.MONEYLINE
        assert pick.pick_value == "New York Yankees"
        assert pick.confidence_percentage == 85.5
        assert pick.confidence_level == ConfidenceLevel.HIGH
        assert pick.status == PickStatus.PENDING
    
    def test_pick_confidence_validation(self, sample_game):
        """Test pick confidence validation."""
        # Below minimum confidence
        with pytest.raises(ValueError):
            Pick(
                game_id=sample_game.id,
                pick_type=PickType.MONEYLINE,
                pick_value="Yankees",
                confidence_percentage=65.0,  # Below 70%
                reasoning="Test reasoning"
            )
        
        # Above maximum confidence  
        with pytest.raises(ValueError):
            Pick(
                game_id=sample_game.id,
                pick_type=PickType.MONEYLINE,
                pick_value="Yankees",
                confidence_percentage=97.0,  # Above 95%
                reasoning="Test reasoning"
            )
    
    def test_confidence_level_auto_assignment(self, sample_game):
        """Test automatic confidence level assignment."""
        # Medium confidence (70-79%)
        pick_medium = Pick(
            game_id=sample_game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="Yankees",
            confidence_percentage=75.0,
            reasoning="Test"
        )
        assert pick_medium.confidence_level == ConfidenceLevel.MEDIUM
        
        # High confidence (80-89%)
        pick_high = Pick(
            game_id=sample_game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="Yankees",
            confidence_percentage=85.0,
            reasoning="Test"
        )
        assert pick_high.confidence_level == ConfidenceLevel.HIGH
        
        # Very high confidence (90-95%)
        pick_very_high = Pick(
            game_id=sample_game.id,
            pick_type=PickType.MONEYLINE,
            pick_value="Yankees",
            confidence_percentage=92.0,
            reasoning="Test"
        )
        assert pick_very_high.confidence_level == ConfidenceLevel.VERY_HIGH


class TestWeatherConditions:
    """Test WeatherConditions model."""
    
    def test_weather_creation(self):
        """Test creating weather conditions."""
        weather = WeatherConditions(
            temperature=72.0,
            humidity=60.0,
            wind_speed=8.0,
            wind_direction="SW",
            precipitation=0.0,
            conditions="Partly Cloudy",
            impact_score=2.5
        )
        
        assert weather.temperature == 72.0
        assert weather.humidity == 60.0
        assert weather.wind_speed == 8.0
        assert weather.wind_direction == "SW"
        assert weather.precipitation == 0.0
        assert weather.conditions == "Partly Cloudy"
        assert weather.impact_score == 2.5
    
    def test_weather_impact_score_validation(self):
        """Test weather impact score validation."""
        # Valid range
        weather = WeatherConditions(impact_score=5.0)
        assert weather.impact_score == 5.0
        
        # Below minimum
        with pytest.raises(ValueError):
            WeatherConditions(impact_score=-1.0)
        
        # Above maximum
        with pytest.raises(ValueError):
            WeatherConditions(impact_score=11.0)


class TestInjuryReport:
    """Test InjuryReport model."""
    
    def test_injury_report_creation(self, sample_team):
        """Test creating an injury report."""
        injury = InjuryReport(
            player_name="Star Player",
            team_id=sample_team.id,
            injury_type="Shoulder",
            status="Questionable",
            impact_level="High",
            last_updated=datetime.now()
        )
        
        assert injury.player_name == "Star Player"
        assert injury.team_id == sample_team.id
        assert injury.injury_type == "Shoulder"
        assert injury.status == "Questionable"
        assert injury.impact_level == "High"


class TestAnalysisRequest:
    """Test AnalysisRequest model."""
    
    def test_analysis_request_creation(self):
        """Test creating an analysis request."""
        request = AnalysisRequest(
            sport=Sport.MLB,
            force_analysis=True
        )
        
        assert request.sport == Sport.MLB
        assert request.force_analysis is True
        assert request.date is None
        assert request.specific_games is None


class TestSystemMetrics:
    """Test SystemMetrics model."""
    
    def test_system_metrics_creation(self):
        """Test creating system metrics."""
        metrics = SystemMetrics(
            total_picks=100,
            wins=65,
            losses=30,
            pushes=5,
            win_rate=65.0,
            average_confidence=82.5,
            picks_by_sport={Sport.MLB: 50, Sport.NBA: 30, Sport.NFL: 20},
            picks_by_confidence={
                ConfidenceLevel.MEDIUM: 20,
                ConfidenceLevel.HIGH: 60,
                ConfidenceLevel.VERY_HIGH: 20
            }
        )
        
        assert metrics.total_picks == 100
        assert metrics.wins == 65
        assert metrics.losses == 30
        assert metrics.pushes == 5
        assert metrics.win_rate == 65.0
        assert metrics.average_confidence == 82.5
        assert metrics.picks_by_sport[Sport.MLB] == 50
        assert metrics.picks_by_confidence[ConfidenceLevel.HIGH] == 60


class TestEnums:
    """Test enum definitions."""
    
    def test_sport_enum(self):
        """Test Sport enum."""
        assert Sport.MLB == "MLB"
        assert Sport.NBA == "NBA"
        assert Sport.NFL == "NFL"
    
    def test_game_status_enum(self):
        """Test GameStatus enum."""
        assert GameStatus.SCHEDULED == "scheduled"
        assert GameStatus.LIVE == "live"
        assert GameStatus.COMPLETED == "completed"
        assert GameStatus.POSTPONED == "postponed"
        assert GameStatus.CANCELLED == "cancelled"
    
    def test_odds_type_enum(self):
        """Test OddsType enum."""
        assert OddsType.MONEYLINE == "moneyline"
        assert OddsType.SPREAD == "spread"
        assert OddsType.TOTALS == "totals"
    
    def test_pick_type_enum(self):
        """Test PickType enum."""
        assert PickType.MONEYLINE == "moneyline"
        assert PickType.SPREAD == "spread"
        assert PickType.TOTALS == "totals"
        assert PickType.OVER == "over"
        assert PickType.UNDER == "under"
    
    def test_pick_status_enum(self):
        """Test PickStatus enum."""
        assert PickStatus.PENDING == "pending"
        assert PickStatus.WON == "won"
        assert PickStatus.LOST == "lost"
        assert PickStatus.PUSH == "push"
    
    def test_confidence_level_enum(self):
        """Test ConfidenceLevel enum."""
        assert ConfidenceLevel.MEDIUM == "medium"
        assert ConfidenceLevel.HIGH == "high"
        assert ConfidenceLevel.VERY_HIGH == "very_high"