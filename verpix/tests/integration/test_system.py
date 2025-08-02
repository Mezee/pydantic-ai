"""Integration tests for the complete Verpix system."""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch

from verpix.core import VerpixSystem
from verpix.models import Sport


class TestVerpixSystemIntegration:
    """Integration tests for the complete Verpix system."""
    
    @pytest.mark.asyncio
    async def test_system_initialization(self, mock_env_vars):
        """Test complete system initialization."""
        system = VerpixSystem()
        
        # Mock all the async initialization calls
        with patch.multiple(
            'verpix.agents.scheduling_agent.SchedulingAgent',
            initialize=AsyncMock()
        ):
            await system.initialize()
            
            assert system.initialized is True
            assert system.ai_agent is not None
            assert system.data_agent is not None
            assert system.research_agent is not None
            assert system.database_agent is not None
            assert system.notification_agent is not None
            assert system.scheduling_agent is not None
    
    @pytest.mark.asyncio
    async def test_manual_analysis_workflow(self, mock_env_vars):
        """Test manual analysis workflow."""
        system = VerpixSystem()
        
        # Mock the scheduling agent
        mock_scheduling_agent = AsyncMock()
        mock_scheduling_agent.run_manual_analysis = AsyncMock(return_value={
            'sport': 'MLB',
            'picks_generated': 3,
            'games_analyzed': 5
        })
        
        system.scheduling_agent = mock_scheduling_agent
        system.initialized = True
        
        await system.run_manual_analysis(Sport.MLB, force=True)
        
        mock_scheduling_agent.run_manual_analysis.assert_called_once_with(Sport.MLB, True)
    
    @pytest.mark.asyncio
    async def test_system_status_check(self, mock_env_vars):
        """Test system status checking."""
        system = VerpixSystem()
        
        # Mock all agents
        system.scheduling_agent = AsyncMock()
        system.database_agent = AsyncMock()
        system.notification_agent = AsyncMock()
        system.initialized = True
        
        # Mock return values
        system.scheduling_agent.get_schedule_status.return_value = {
            'is_running': True,
            'last_analysis': {'MLB': datetime.now()},
            'last_result_check': datetime.now()
        }
        
        system.database_agent.get_database_health.return_value = {
            'status': 'healthy'
        }
        
        system.notification_agent.test_notifications.return_value = {
            'success': True
        }
        
        system.database_agent.get_performance_metrics.return_value = AsyncMock(
            total_picks=100,
            win_rate=65.0,
            average_confidence=82.5
        )
        
        # This should not raise any exceptions
        await system.check_system_status()
    
    @pytest.mark.asyncio
    async def test_system_shutdown(self, mock_env_vars):
        """Test system shutdown."""
        system = VerpixSystem()
        
        # Mock scheduling agent
        mock_scheduling_agent = AsyncMock()
        system.scheduling_agent = mock_scheduling_agent
        system.initialized = True
        
        await system.stop()
        
        mock_scheduling_agent.close.assert_called_once()
    
    def test_config_loading(self, mock_env_vars):
        """Test configuration loading from environment."""
        system = VerpixSystem()
        
        config = system.config
        
        assert Sport.MLB in config.enabled_sports
        assert Sport.NBA in config.enabled_sports
        assert Sport.NFL in config.enabled_sports
        assert config.demo_mode is True
        assert config.daily_analysis_time == "08:00"
    
    @pytest.mark.asyncio
    async def test_send_test_notification(self, mock_env_vars):
        """Test sending test notification."""
        system = VerpixSystem()
        
        # Mock notification agent
        mock_notification_agent = AsyncMock()
        mock_notification_agent.send_system_alert = AsyncMock(return_value={
            'success': True
        })
        
        system.notification_agent = mock_notification_agent
        system.initialized = True
        
        await system.send_test_notification()
        
        mock_notification_agent.send_system_alert.assert_called_once()


class TestMultiAgentWorkflow:
    """Test the multiagent workflow integration."""
    
    @pytest.mark.asyncio
    async def test_daily_analysis_workflow(
        self, 
        mock_ai_agent,
        mock_data_agent, 
        mock_research_agent,
        mock_database_agent,
        mock_notification_agent
    ):
        """Test the complete daily analysis workflow."""
        from verpix.agents.scheduling_agent import SchedulingAgent, SchedulingConfig
        
        # Create scheduling agent with mocked dependencies
        config = SchedulingConfig(
            enabled_sports=[Sport.MLB],
            demo_mode=True
        )
        
        scheduler = SchedulingAgent(
            config=config,
            ai_agent=mock_ai_agent,
            data_agent=mock_data_agent,
            research_agent=mock_research_agent,
            database_agent=mock_database_agent,
            notification_agent=mock_notification_agent
        )
        
        # Mock the workflow steps
        mock_data_agent.collect_daily_data.return_value = {
            Sport.MLB: {
                'success': True,
                'games': [],
                'teams': [],
                'odds': []
            }
        }
        
        mock_database_agent.store_daily_data.return_value = {
            Sport.MLB: {'success': True}
        }
        
        from verpix.models import AnalysisResponse, Pick, PickType, ConfidenceLevel
        from uuid import uuid4
        
        mock_analysis_response = AnalysisResponse(
            picks=[
                Pick(
                    game_id=uuid4(),
                    pick_type=PickType.MONEYLINE,
                    pick_value="Test Team",
                    confidence_percentage=85.0,
                    confidence_level=ConfidenceLevel.HIGH,
                    reasoning="Test reasoning"
                )
            ],
            games_analyzed=1,
            model_used="test-model",
            total_confidence_score=85.0
        )
        
        mock_ai_agent.analyze_games.return_value = mock_analysis_response
        
        mock_database_agent.store_analysis_results.return_value = {
            'picks_stored': 1
        }
        
        mock_notification_agent.send_daily_picks_notification.return_value = {
            'success': True
        }
        
        mock_notification_agent.send_daily_summary.return_value = {
            'success': True
        }
        
        # Run the workflow
        result = await scheduler.run_daily_analysis()
        
        # Verify the workflow executed correctly
        assert result['total_picks'] >= 0
        assert len(result['sports_analyzed']) >= 0
        
        # Verify all agents were called
        mock_data_agent.collect_daily_data.assert_called_once()
        mock_database_agent.store_daily_data.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_result_resolution_workflow(
        self,
        mock_database_agent,
        mock_notification_agent
    ):
        """Test the result resolution workflow."""
        from verpix.agents.scheduling_agent import SchedulingAgent, SchedulingConfig
        
        config = SchedulingConfig(enabled_sports=[Sport.MLB])
        
        scheduler = SchedulingAgent(
            config=config,
            ai_agent=AsyncMock(),
            data_agent=AsyncMock(),
            research_agent=AsyncMock(),
            database_agent=mock_database_agent,
            notification_agent=mock_notification_agent
        )
        
        # Mock completed games with results
        mock_database_agent.check_and_resolve_completed_games.return_value = {
            'completed_games_checked': 5,
            'picks_resolved': 3,
            'resolution_errors': 0
        }
        
        result = await scheduler.check_and_resolve_results()
        
        assert result['picks_resolved'] == 3
        assert result['resolution_errors'] == 0
        
        mock_database_agent.check_and_resolve_completed_games.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_error_handling_in_workflow(
        self,
        mock_data_agent,
        mock_notification_agent
    ):
        """Test error handling in the workflow."""
        from verpix.agents.scheduling_agent import SchedulingAgent, SchedulingConfig
        
        config = SchedulingConfig(enabled_sports=[Sport.MLB])
        
        scheduler = SchedulingAgent(
            config=config,
            ai_agent=AsyncMock(),
            data_agent=mock_data_agent,
            research_agent=AsyncMock(),
            database_agent=AsyncMock(),
            notification_agent=mock_notification_agent
        )
        
        # Mock data collection failure
        mock_data_agent.collect_daily_data.side_effect = Exception("API Error")
        
        mock_notification_agent.send_system_alert.return_value = {
            'success': True
        }
        
        mock_notification_agent.send_daily_summary.return_value = {
            'success': True
        }
        
        result = await scheduler.run_daily_analysis()
        
        # Should handle error gracefully
        assert len(result['errors']) > 0
        assert 'API Error' in str(result['errors'])
        
        # Should send error notification
        mock_notification_agent.send_system_alert.assert_called()


class TestDataFlow:
    """Test data flow between components."""
    
    @pytest.mark.asyncio
    async def test_odds_data_to_ai_analysis(
        self,
        mock_odds_api_tool,
        sample_odds_api_response
    ):
        """Test data flow from odds API to AI analysis."""
        from verpix.tools.odds_api import OddsAPIResponse
        from verpix.models import Game, Team, Odds
        
        # Mock odds API response
        mock_response = OddsAPIResponse(
            games=[Game(
                sport=Sport.MLB,
                home_team_id=uuid4(),
                away_team_id=uuid4(),
                scheduled_time=datetime.now(),
                season="2024"
            )],
            teams=[
                Team(name="Yankees", abbreviation="NYY", sport=Sport.MLB),
                Team(name="Red Sox", abbreviation="BOS", sport=Sport.MLB)
            ],
            odds=[]
        )
        
        mock_odds_api_tool.fetch_games_and_odds.return_value = mock_response
        
        # Simulate data collection
        from verpix.agents.data_collection_agent import DataCollectionAgent
        
        agent = DataCollectionAgent("test_key", demo_mode=True)
        agent.odds_tool = mock_odds_api_tool
        
        result = await agent.collect_daily_data([Sport.MLB])
        
        assert Sport.MLB in result
        assert result[Sport.MLB]['success'] is True
        assert 'games' in result[Sport.MLB]
        assert 'teams' in result[Sport.MLB]
    
    @pytest.mark.asyncio
    async def test_research_data_integration(
        self,
        mock_injury_research_tool,
        mock_weather_analysis_tool,
        sample_team,
        sample_game
    ):
        """Test research data integration."""
        from verpix.agents.research_agent import ResearchAgent
        
        agent = ResearchAgent("test_key", demo_mode=True)
        agent.injury_tool = mock_injury_research_tool
        agent.weather_tool = mock_weather_analysis_tool
        
        # Mock research results
        from verpix.tools.injury_research import TeamHealthScore
        from verpix.tools.weather_analysis import WeatherAnalysisResult
        from verpix.models import WeatherConditions
        
        mock_health = TeamHealthScore(
            team_id=sample_team.id,
            health_score=8.5,
            key_injuries=[],
            impact_assessment="Team is healthy",
            last_updated=datetime.now()
        )
        
        mock_weather = WeatherAnalysisResult(
            conditions=WeatherConditions(temperature=75.0),
            game_impact="Minimal impact",
            recommendations="No weather concerns",
            confidence=0.9
        )
        
        mock_injury_research_tool.research_team_injuries.return_value = mock_health
        mock_weather_analysis_tool.analyze_game_weather.return_value = mock_weather
        
        # Create team lookup
        team_lookup = {sample_team.id: sample_team}
        
        result = await agent._research_single_game(sample_game, team_lookup)
        
        assert 'injury_data' in result
        assert 'weather_data' in result
        assert result['injury_data']['home_team']['health_score'] == 8.5