"""Pytest configuration and fixtures for Verpix tests."""

import asyncio
import os
from datetime import datetime
from typing import Generator, AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock

from verpix.models import Sport, Team, Game, Pick, PickType, ConfidenceLevel
from verpix.tools import OddsAPITool, InjuryResearchTool, WeatherAnalysisTool, DatabaseTool, TelegramNotificationTool
from verpix.agents import AIAnalysisAgent, DataCollectionAgent, ResearchAgent, DatabaseAgent, NotificationAgent


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_env_vars(monkeypatch):
    """Mock environment variables for testing."""
    test_env = {
        "DATABASE_URL": "postgresql://test:test@localhost:5432/verpix_test",
        "ANTHROPIC_API_KEY": "test_anthropic_key",
        "ODDS_API_KEY": "test_odds_key",
        "TAVILY_API_KEY": "test_tavily_key", 
        "TELEGRAM_BOT_TOKEN": "test_telegram_token",
        "TELEGRAM_CHAT_ID": "test_chat_id",
        "DEMO_MODE": "true",
        "ENABLED_SPORTS": "MLB,NBA,NFL"
    }
    
    for key, value in test_env.items():
        monkeypatch.setenv(key, value)
    
    return test_env


@pytest.fixture
def sample_team() -> Team:
    """Create a sample team for testing."""
    return Team(
        name="Test Yankees",
        abbreviation="TYY",
        sport=Sport.MLB,
        city="Test City"
    )


@pytest.fixture
def sample_game(sample_team) -> Game:
    """Create a sample game for testing."""
    away_team = Team(
        name="Test Red Sox", 
        abbreviation="TRS",
        sport=Sport.MLB,
        city="Test Boston"
    )
    
    return Game(
        sport=Sport.MLB,
        home_team_id=sample_team.id,
        away_team_id=away_team.id,
        scheduled_time=datetime.now(),
        season="2024"
    )


@pytest.fixture
def sample_pick(sample_game) -> Pick:
    """Create a sample pick for testing."""
    return Pick(
        game_id=sample_game.id,
        pick_type=PickType.MONEYLINE,
        pick_value="Test Yankees",
        confidence_percentage=85.5,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Strong offensive performance and favorable matchup against opposing pitcher.",
        best_bookmaker="FanDuel",
        recommended_odds=-150
    )


@pytest.fixture
def mock_odds_api_tool():
    """Mock OddsAPITool for testing."""
    mock_tool = AsyncMock(spec=OddsAPITool)
    mock_tool.demo_mode = True
    mock_tool.fetch_games_and_odds = AsyncMock()
    mock_tool.close = AsyncMock()
    return mock_tool


@pytest.fixture  
def mock_injury_research_tool():
    """Mock InjuryResearchTool for testing."""
    mock_tool = AsyncMock(spec=InjuryResearchTool)
    mock_tool.demo_mode = True
    mock_tool.research_team_injuries = AsyncMock()
    mock_tool.close = AsyncMock()
    return mock_tool


@pytest.fixture
def mock_weather_analysis_tool():
    """Mock WeatherAnalysisTool for testing."""
    mock_tool = AsyncMock(spec=WeatherAnalysisTool)
    mock_tool.demo_mode = True
    mock_tool.analyze_game_weather = AsyncMock()
    mock_tool.close = AsyncMock()
    return mock_tool


@pytest.fixture
def mock_database_tool():
    """Mock DatabaseTool for testing."""
    mock_tool = AsyncMock(spec=DatabaseTool)
    mock_tool.init_pool = AsyncMock()
    mock_tool.close_pool = AsyncMock()
    mock_tool.create_tables = AsyncMock()
    mock_tool.store_team = AsyncMock(return_value=True)
    mock_tool.store_game = AsyncMock(return_value=True)
    mock_tool.store_odds = AsyncMock(return_value=True)
    mock_tool.store_pick = AsyncMock(return_value=True)
    mock_tool.get_games_by_date = AsyncMock(return_value=[])
    mock_tool.get_system_metrics = AsyncMock()
    return mock_tool


@pytest.fixture
def mock_telegram_tool():
    """Mock TelegramNotificationTool for testing."""
    mock_tool = AsyncMock(spec=TelegramNotificationTool)
    mock_tool.demo_mode = True
    mock_tool.send_daily_picks = AsyncMock()
    mock_tool.send_pick_results = AsyncMock()
    mock_tool.send_system_metrics = AsyncMock()
    mock_tool.test_connection = AsyncMock(return_value=True)
    return mock_tool


@pytest_asyncio.fixture
async def mock_ai_agent(mock_env_vars):
    """Mock AIAnalysisAgent for testing."""
    # Mock the agent without actual API calls
    mock_agent = AsyncMock(spec=AIAnalysisAgent)
    mock_agent.analyze_games = AsyncMock()
    return mock_agent


@pytest_asyncio.fixture
async def mock_data_agent(mock_odds_api_tool):
    """Mock DataCollectionAgent for testing."""
    mock_agent = AsyncMock(spec=DataCollectionAgent)
    mock_agent.odds_tool = mock_odds_api_tool
    mock_agent.collect_daily_data = AsyncMock()
    mock_agent.close = AsyncMock()
    return mock_agent


@pytest_asyncio.fixture
async def mock_research_agent(mock_injury_research_tool, mock_weather_analysis_tool):
    """Mock ResearchAgent for testing."""
    mock_agent = AsyncMock(spec=ResearchAgent)
    mock_agent.injury_tool = mock_injury_research_tool
    mock_agent.weather_tool = mock_weather_analysis_tool
    mock_agent.conduct_comprehensive_research = AsyncMock()
    mock_agent.close = AsyncMock()
    return mock_agent


@pytest_asyncio.fixture
async def mock_database_agent(mock_database_tool):
    """Mock DatabaseAgent for testing."""
    mock_agent = AsyncMock(spec=DatabaseAgent)
    mock_agent.db_tool = mock_database_tool
    mock_agent.initialize = AsyncMock()
    mock_agent.store_daily_data = AsyncMock()
    mock_agent.close = AsyncMock()
    return mock_agent


@pytest_asyncio.fixture
async def mock_notification_agent(mock_telegram_tool):
    """Mock NotificationAgent for testing."""
    mock_agent = AsyncMock(spec=NotificationAgent)
    mock_agent.telegram_tool = mock_telegram_tool
    mock_agent.send_daily_picks_notification = AsyncMock()
    mock_agent.test_notifications = AsyncMock(return_value={'success': True})
    return mock_agent


@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient for testing."""
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.json.return_value = {"test": "data"}
    mock_response.raise_for_status.return_value = None
    mock_client.get.return_value = mock_response
    mock_client.post.return_value = mock_response
    mock_client.aclose = AsyncMock()
    return mock_client


@pytest.fixture
def sample_odds_api_response():
    """Sample odds API response for testing."""
    return [
        {
            "id": "test_game_id",
            "sport_key": "baseball_mlb",
            "sport_title": "MLB",
            "commence_time": "2024-03-01T20:00:00Z",
            "home_team": "New York Yankees",
            "away_team": "Boston Red Sox",
            "bookmakers": [
                {
                    "key": "fanduel",
                    "title": "FanDuel",
                    "last_update": "2024-03-01T19:00:00Z",
                    "markets": [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "New York Yankees", "price": -150},
                                {"name": "Boston Red Sox", "price": 130}
                            ]
                        },
                        {
                            "key": "spreads",
                            "outcomes": [
                                {"name": "New York Yankees", "price": -110, "point": -1.5},
                                {"name": "Boston Red Sox", "price": -110, "point": 1.5}
                            ]
                        },
                        {
                            "key": "totals",
                            "outcomes": [
                                {"name": "Over", "price": -105, "point": 8.5},
                                {"name": "Under", "price": -115, "point": 8.5}
                            ]
                        }
                    ]
                }
            ]
        }
    ]


# Test database fixtures
@pytest.fixture
def test_database_url():
    """Test database URL."""
    return "postgresql://test:test@localhost:5432/verpix_test"


@pytest.fixture
def clean_database():
    """Ensure clean database state for testing."""
    # This would clean up the test database
    # For now, just return a flag
    return True


# Mock responses for external APIs
@pytest.fixture
def mock_tavily_response():
    """Mock Tavily search response."""
    return {
        "results": [
            {
                "title": "Team Injury Report",
                "content": "Star quarterback is questionable with shoulder injury. Running back is probable with hamstring strain.",
                "url": "https://example.com/injury-report"
            }
        ]
    }


@pytest.fixture
def mock_weather_response():
    """Mock weather API response."""
    return {
        "temperature": 72.0,
        "humidity": 65.0,
        "wind_speed": 8.0,
        "wind_direction": "SW",
        "conditions": "Partly Cloudy",
        "precipitation": 0.0
    }


# Utility fixtures
@pytest.fixture
def freeze_time():
    """Freeze time for consistent testing."""
    from unittest.mock import patch
    test_time = datetime(2024, 3, 1, 12, 0, 0)
    
    with patch('verpix.models.datetime') as mock_datetime:
        mock_datetime.now.return_value = test_time
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        yield test_time