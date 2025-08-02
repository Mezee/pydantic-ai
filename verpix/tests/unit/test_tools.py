"""Unit tests for Verpix tools."""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from verpix.models import Sport, Team, Game, WeatherConditions
from verpix.tools import (
    OddsAPITool, InjuryResearchTool, WeatherAnalysisTool,
    DatabaseTool, TelegramNotificationTool
)


class TestOddsAPITool:
    """Test OddsAPITool."""
    
    def test_init(self):
        """Test tool initialization."""
        tool = OddsAPITool("test_api_key", demo_mode=True)
        assert tool.api_key == "test_api_key"
        assert tool.demo_mode is True
        assert tool.base_url == "https://api.the-odds-api.com/v4"
    
    @pytest.mark.asyncio
    async def test_fetch_games_demo_mode(self):
        """Test fetching games in demo mode."""
        tool = OddsAPITool("test_key", demo_mode=True)
        
        result = await tool.fetch_games_and_odds(Sport.MLB)
        
        assert result.games
        assert result.odds
        assert result.teams
        assert len(result.games) >= 1
        assert len(result.teams) >= 2
    
    @pytest.mark.asyncio
    async def test_fetch_games_api_call(self, mock_httpx_client, sample_odds_api_response):
        """Test fetching games with actual API call."""
        with patch('httpx.AsyncClient', return_value=mock_httpx_client):
            mock_httpx_client.get.return_value.json.return_value = sample_odds_api_response
            
            tool = OddsAPITool("test_key", demo_mode=False)
            tool.client = mock_httpx_client
            
            result = await tool.fetch_games_and_odds(Sport.MLB)
            
            assert mock_httpx_client.get.called
            assert result.games
            assert result.teams
    
    def test_generate_team_abbreviation(self):
        """Test team abbreviation generation."""
        tool = OddsAPITool("test_key")
        
        # Known team
        abbr = tool._generate_team_abbreviation("New York Yankees")
        assert abbr == "NYY"
        
        # Unknown team
        abbr = tool._generate_team_abbreviation("Unknown Team")
        assert abbr == "UNK"
    
    @pytest.mark.asyncio
    async def test_close(self):
        """Test closing the tool."""
        tool = OddsAPITool("test_key")
        tool.client = AsyncMock()
        
        await tool.close()
        tool.client.aclose.assert_called_once()


class TestInjuryResearchTool:
    """Test InjuryResearchTool."""
    
    def test_init(self):
        """Test tool initialization."""
        tool = InjuryResearchTool("test_api_key", demo_mode=True)
        assert tool.demo_mode is True
    
    @pytest.mark.asyncio
    async def test_research_team_injuries_demo_mode(self, sample_team):
        """Test researching team injuries in demo mode."""
        tool = InjuryResearchTool("test_key", demo_mode=True)
        
        result = await tool.research_team_injuries(sample_team)
        
        assert result.team_id == sample_team.id
        assert isinstance(result.health_score, float)
        assert 0 <= result.health_score <= 10
        assert result.key_injuries is not None
        assert result.impact_assessment
    
    @pytest.mark.asyncio
    async def test_research_game_injury_impact(self):
        """Test researching injury impact for a game."""
        tool = InjuryResearchTool("test_key", demo_mode=True)
        
        home_team = Team(name="Home Team", abbreviation="HT", sport=Sport.NFL)
        away_team = Team(name="Away Team", abbreviation="AT", sport=Sport.NFL)
        
        result = await tool.research_game_injury_impact(
            home_team, away_team, datetime.now()
        )
        
        assert "home" in result
        assert "away" in result
        assert result["home"].team_id == home_team.id
        assert result["away"].team_id == away_team.id
    
    def test_get_sport_full_name(self):
        """Test getting full sport name."""
        tool = InjuryResearchTool("test_key")
        
        assert tool._get_sport_full_name(Sport.MLB) == "baseball MLB"
        assert tool._get_sport_full_name(Sport.NBA) == "basketball NBA"
        assert tool._get_sport_full_name(Sport.NFL) == "football NFL"
    
    def test_calculate_health_score(self):
        """Test health score calculation."""
        tool = InjuryResearchTool("test_key")
        
        # No injuries
        score = tool._calculate_health_score([])
        assert score == 10.0
        
        # Mock injury with high impact
        from verpix.models import InjuryReport
        from uuid import uuid4
        
        injury = InjuryReport(
            player_name="Test Player",
            team_id=uuid4(),
            injury_type="Knee", 
            status="Out",
            impact_level="High",
            last_updated=datetime.now()
        )
        
        score = tool._calculate_health_score([injury])
        assert score < 10.0


class TestWeatherAnalysisTool:
    """Test WeatherAnalysisTool."""
    
    def test_init(self):
        """Test tool initialization."""
        tool = WeatherAnalysisTool(demo_mode=True)
        assert tool.demo_mode is True
        assert Sport.MLB in tool.OUTDOOR_SPORTS
        assert Sport.NFL in tool.OUTDOOR_SPORTS
        assert Sport.NBA not in tool.OUTDOOR_SPORTS
    
    @pytest.mark.asyncio
    async def test_analyze_indoor_game(self):
        """Test analyzing indoor game (NBA)."""
        tool = WeatherAnalysisTool()
        
        # NBA game (indoor)
        game = Game(
            sport=Sport.NBA,
            home_team_id=uuid4(),
            away_team_id=uuid4(),
            scheduled_time=datetime.now(),
            season="2024"
        )
        
        result = await tool.analyze_game_weather(game)
        assert result is None  # No weather analysis for indoor sports
    
    @pytest.mark.asyncio
    async def test_analyze_outdoor_game_demo(self, sample_game):
        """Test analyzing outdoor game in demo mode."""
        tool = WeatherAnalysisTool(demo_mode=True)
        
        # Ensure it's an outdoor sport
        sample_game.sport = Sport.MLB
        
        result = await tool.analyze_game_weather(sample_game)
        
        assert result is not None
        assert result.conditions
        assert result.game_impact
        assert result.recommendations
        assert 0 <= result.confidence <= 1
    
    def test_calculate_weather_impact_score(self):
        """Test weather impact score calculation."""
        tool = WeatherAnalysisTool()
        
        # Mild conditions
        score = tool._calculate_weather_impact_score(75.0, 5.0, 0.0, "Clear")
        assert score < 2.0
        
        # Severe conditions
        score = tool._calculate_weather_impact_score(25.0, 25.0, 1.0, "Storm")
        assert score > 5.0
        
        # Score should not exceed 10
        score = tool._calculate_weather_impact_score(0.0, 50.0, 5.0, "Blizzard")
        assert score <= 10.0


class TestDatabaseTool:
    """Test DatabaseTool."""
    
    def test_init(self):
        """Test tool initialization."""
        tool = DatabaseTool("postgresql://test:test@localhost/test")
        assert tool.database_url == "postgresql://test:test@localhost/test"
        assert tool.pool is None
    
    @pytest.mark.asyncio
    async def test_init_pool(self, test_database_url):
        """Test initializing connection pool."""
        tool = DatabaseTool(test_database_url)
        
        # Mock the pool creation
        with patch('asyncpg.create_pool') as mock_create_pool:
            mock_pool = AsyncMock()
            mock_create_pool.return_value = mock_pool
            
            await tool.init_pool()
            
            assert tool.pool == mock_pool
            mock_create_pool.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_store_team(self, sample_team, mock_database_tool):
        """Test storing a team."""
        result = await mock_database_tool.store_team(sample_team)
        assert result is True
        mock_database_tool.store_team.assert_called_once_with(sample_team)
    
    @pytest.mark.asyncio
    async def test_store_game(self, sample_game, mock_database_tool):
        """Test storing a game."""
        result = await mock_database_tool.store_game(sample_game)
        assert result is True
        mock_database_tool.store_game.assert_called_once_with(sample_game)


class TestTelegramNotificationTool:
    """Test TelegramNotificationTool."""
    
    def test_init(self):
        """Test tool initialization."""
        tool = TelegramNotificationTool("test_token", "test_chat", demo_mode=True)
        assert tool.chat_id == "test_chat"
        assert tool.demo_mode is True
    
    @pytest.mark.asyncio
    async def test_send_daily_picks_demo(self, sample_pick, sample_game, sample_team):
        """Test sending daily picks in demo mode."""
        tool = TelegramNotificationTool("test_token", "test_chat", demo_mode=True)
        
        result = await tool.send_daily_picks([sample_pick], [sample_game], [sample_team])
        
        assert result.success is True
        assert result.message_id is not None
    
    @pytest.mark.asyncio 
    async def test_send_empty_picks(self):
        """Test sending empty picks list."""
        tool = TelegramNotificationTool("test_token", "test_chat", demo_mode=True)
        
        result = await tool.send_daily_picks([], [], [])
        
        assert result.success is True
        assert result.message_id is None
    
    def test_get_confidence_emoji(self):
        """Test confidence level emoji mapping."""
        tool = TelegramNotificationTool("test_token", "test_chat")
        
        from verpix.models import ConfidenceLevel
        
        assert tool._get_confidence_emoji(ConfidenceLevel.MEDIUM) == "🟡"
        assert tool._get_confidence_emoji(ConfidenceLevel.HIGH) == "🟠"
        assert tool._get_confidence_emoji(ConfidenceLevel.VERY_HIGH) == "🔴"
    
    def test_get_pick_emoji(self):
        """Test pick type emoji mapping."""
        tool = TelegramNotificationTool("test_token", "test_chat")
        
        assert tool._get_pick_emoji("moneyline") == "💰"
        assert tool._get_pick_emoji("spread") == "📊"
        assert tool._get_pick_emoji("totals") == "📈"
        assert tool._get_pick_emoji("over") == "⬆️"
        assert tool._get_pick_emoji("under") == "⬇️"
    
    @pytest.mark.asyncio
    async def test_test_connection_demo(self):
        """Test connection in demo mode."""
        tool = TelegramNotificationTool("test_token", "test_chat", demo_mode=True)
        
        result = await tool.test_connection()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_send_system_alert(self):
        """Test sending system alert."""
        tool = TelegramNotificationTool("test_token", "test_chat", demo_mode=True)
        
        result = await tool.send_error_notification("Test error message")
        
        assert result.success is True