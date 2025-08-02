"""Scheduling Agent - Orchestrates the entire system with automated workflows."""

import asyncio
import schedule
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

from ..models import Sport, AnalysisRequest
from .ai_analysis_agent import AIAnalysisAgent, AnalysisContext
from .data_collection_agent import DataCollectionAgent
from .research_agent import ResearchAgent
from .database_agent import DatabaseAgent
from .notification_agent import NotificationAgent


@dataclass
class SchedulingConfig:
    """Configuration for scheduling operations."""
    enabled_sports: List[Sport]
    daily_analysis_time: str = "08:00"  # 8 AM ET
    result_check_interval: int = 4  # hours
    performance_report_time: str = "20:00"  # 8 PM ET
    timezone: str = "US/Eastern"
    demo_mode: bool = False


class SchedulingAgent:
    """Agent responsible for orchestrating all system operations on schedule."""
    
    def __init__(
        self,
        config: SchedulingConfig,
        ai_agent: AIAnalysisAgent,
        data_agent: DataCollectionAgent,
        research_agent: ResearchAgent,
        database_agent: DatabaseAgent,
        notification_agent: NotificationAgent
    ):
        self.config = config
        self.ai_agent = ai_agent
        self.data_agent = data_agent
        self.research_agent = research_agent
        self.database_agent = database_agent
        self.notification_agent = notification_agent
        
        self.is_running = False
        self.last_analysis = {}
        self.last_result_check = None
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """Initialize all agents and setup scheduling."""
        try:
            # Initialize database first
            await self.database_agent.initialize()
            
            # Test notification system
            notification_test = await self.notification_agent.test_notifications()
            if not notification_test['success']:
                self.logger.warning(f"Notification test failed: {notification_test['message']}")
            
            # Send startup notification
            await self.notification_agent.send_startup_notification()
            
            # Schedule daily tasks
            self._setup_schedules()
            
            self.logger.info("Scheduling agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize scheduling agent: {e}")
            await self.notification_agent.send_system_alert(
                'initialization_error',
                f"Failed to initialize system: {str(e)}",
                'error'
            )
            raise
    
    def _setup_schedules(self):
        """Setup all scheduled tasks."""
        # Daily analysis at 8 AM ET
        schedule.every().day.at(self.config.daily_analysis_time).do(self._schedule_daily_analysis)
        
        # Result checking every 4 hours
        for hour in range(0, 24, self.config.result_check_interval):
            schedule.every().day.at(f"{hour:02d}:00").do(self._schedule_result_check)
        
        # Performance report at 8 PM ET
        schedule.every().day.at(self.config.performance_report_time).do(self._schedule_performance_report)
        
        # Weekly cleanup on Sunday at 2 AM
        schedule.every().sunday.at("02:00").do(self._schedule_cleanup)
        
        self.logger.info("Scheduled tasks configured")
    
    def _schedule_daily_analysis(self):
        """Schedule daily analysis for all enabled sports."""
        asyncio.create_task(self.run_daily_analysis())
    
    def _schedule_result_check(self):
        """Schedule result checking and resolution."""
        asyncio.create_task(self.check_and_resolve_results())
    
    def _schedule_performance_report(self):
        """Schedule performance reporting."""
        asyncio.create_task(self.generate_performance_report())
    
    def _schedule_cleanup(self):
        """Schedule system cleanup tasks."""
        asyncio.create_task(self.run_system_cleanup())
    
    async def run_daily_analysis(self) -> dict:
        """Run the complete daily analysis workflow."""
        self.logger.info("Starting daily analysis workflow")
        
        results = {
            'timestamp': datetime.now(),
            'sports_analyzed': [],
            'total_picks': 0,
            'errors': []
        }
        
        try:
            # Step 1: Collect data for all enabled sports
            self.logger.info("Collecting sports data...")
            collected_data = await self.data_agent.collect_daily_data(self.config.enabled_sports)
            
            # Step 2: Store collected data
            self.logger.info("Storing collected data...")
            storage_results = await self.database_agent.store_daily_data(collected_data)
            
            # Step 3: Analyze each sport
            for sport in self.config.enabled_sports:
                try:
                    sport_result = await self._analyze_sport(sport, collected_data.get(sport, {}))
                    results['sports_analyzed'].append(sport_result)
                    results['total_picks'] += sport_result.get('picks_generated', 0)
                    
                except Exception as e:
                    error_msg = f"Failed to analyze {sport.value}: {str(e)}"
                    self.logger.error(error_msg)
                    results['errors'].append(error_msg)
                    
                    # Send error notification
                    await self.notification_agent.send_system_alert(
                        'analysis_error',
                        error_msg,
                        'error'
                    )
            
            # Step 4: Send daily summary
            await self.notification_agent.send_daily_summary(
                results['total_picks'],
                len(results['sports_analyzed']),
                {'success': len(results['errors']) == 0}
            )
            
            self.logger.info(f"Daily analysis completed. Generated {results['total_picks']} picks")
            
        except Exception as e:
            error_msg = f"Daily analysis workflow failed: {str(e)}"
            self.logger.error(error_msg)
            results['errors'].append(error_msg)
            
            await self.notification_agent.send_system_alert(
                'workflow_error',
                error_msg,
                'critical'
            )
        
        return results
    
    async def _analyze_sport(self, sport: Sport, sport_data: dict) -> dict:
        """Analyze a specific sport and generate picks."""
        self.logger.info(f"Analyzing {sport.value} games")
        
        if not sport_data.get('success', False):
            raise Exception(f"No valid data available for {sport.value}")
        
        games = sport_data['games']
        teams = sport_data['teams']
        odds = sport_data['odds']
        
        # Conduct research
        self.logger.info(f"Conducting research for {sport.value}")
        research_results = await self.research_agent.conduct_comprehensive_research(games, teams)
        
        # Create analysis context
        analysis_context = AnalysisContext(
            odds_tool=self.data_agent.odds_tool,
            injury_tool=self.research_agent.injury_tool,
            weather_tool=self.research_agent.weather_tool,
            sport=sport,
            games=games,
            teams=teams
        )
        
        # Generate picks using AI agent
        self.logger.info(f"Generating picks for {sport.value}")
        analysis_request = AnalysisRequest(sport=sport)
        analysis_response = await self.ai_agent.analyze_games(analysis_request, analysis_context)
        
        # Store picks in database
        self.logger.info(f"Storing {len(analysis_response.picks)} picks for {sport.value}")
        storage_result = await self.database_agent.store_analysis_results(analysis_response.picks)
        
        # Send picks notification
        self.logger.info(f"Sending picks notification for {sport.value}")
        notification_result = await self.notification_agent.send_daily_picks_notification(
            analysis_response.picks,
            games,
            teams
        )
        
        self.last_analysis[sport] = datetime.now()
        
        return {
            'sport': sport.value,
            'games_analyzed': analysis_response.games_analyzed,
            'picks_generated': len(analysis_response.picks),
            'picks_stored': storage_result['picks_stored'],
            'notification_sent': notification_result['success'],
            'analysis_confidence': analysis_response.total_confidence_score,
            'research_data': len(research_results)
        }
    
    async def check_and_resolve_results(self) -> dict:
        """Check completed games and resolve pending picks."""
        self.logger.info("Checking and resolving completed games")
        
        try:
            # Get completed games and resolve picks
            resolution_results = await self.database_agent.check_and_resolve_completed_games()
            
            if resolution_results['picks_resolved'] > 0:
                # Get system metrics for results notification
                metrics = await self.database_agent.get_performance_metrics()
                
                # Send results notification (this would need the actual resolved picks)
                # For now, we'll skip the detailed notification
                self.logger.info(f"Resolved {resolution_results['picks_resolved']} picks")
            
            self.last_result_check = datetime.now()
            
            return resolution_results
            
        except Exception as e:
            error_msg = f"Failed to check and resolve results: {str(e)}"
            self.logger.error(error_msg)
            
            await self.notification_agent.send_system_alert(
                'resolution_error',
                error_msg,
                'error'
            )
            
            return {'error': error_msg}
    
    async def generate_performance_report(self) -> dict:
        """Generate and send performance report."""
        self.logger.info("Generating performance report")
        
        try:
            # Get system metrics
            metrics = await self.database_agent.get_performance_metrics()
            
            # Send performance report
            report_result = await self.notification_agent.send_performance_report(metrics)
            
            return {
                'success': report_result['success'],
                'metrics': {
                    'total_picks': metrics.total_picks,
                    'win_rate': metrics.win_rate,
                    'average_confidence': metrics.average_confidence
                }
            }
            
        except Exception as e:
            error_msg = f"Failed to generate performance report: {str(e)}"
            self.logger.error(error_msg)
            
            await self.notification_agent.send_system_alert(
                'report_error',
                error_msg,
                'error'
            )
            
            return {'error': error_msg}
    
    async def run_system_cleanup(self) -> dict:
        """Run weekly system cleanup tasks."""
        self.logger.info("Running system cleanup")
        
        try:
            # Clear research cache
            self.research_agent.clear_cache(older_than_hours=168)  # 1 week
            
            # Clean up old database data
            cleanup_result = await self.database_agent.cleanup_old_data(days_to_keep=90)
            
            # Check database health
            health_check = await self.database_agent.get_database_health()
            
            self.logger.info("System cleanup completed")
            
            return {
                'cleanup_result': cleanup_result,
                'database_health': health_check
            }
            
        except Exception as e:
            error_msg = f"System cleanup failed: {str(e)}"
            self.logger.error(error_msg)
            
            await self.notification_agent.send_system_alert(
                'cleanup_error',
                error_msg,
                'warning'
            )
            
            return {'error': error_msg}
    
    async def run_manual_analysis(self, sport: Sport, force: bool = False) -> dict:
        """Run manual analysis for a specific sport."""
        self.logger.info(f"Running manual analysis for {sport.value}")
        
        # Check if recent analysis exists
        if not force and sport in self.last_analysis:
            time_since_last = datetime.now() - self.last_analysis[sport]
            if time_since_last.total_seconds() < 3600:  # Less than 1 hour
                return {
                    'skipped': True,
                    'reason': 'Recent analysis exists, use force=True to override'
                }
        
        # Collect fresh data
        collected_data = await self.data_agent.collect_daily_data([sport])
        
        # Store data
        await self.database_agent.store_daily_data(collected_data)
        
        # Run analysis
        result = await self._analyze_sport(sport, collected_data[sport])
        
        return result
    
    def start_scheduler(self):
        """Start the background scheduler."""
        self.is_running = True
        self.logger.info("Scheduler started")
        
        async def scheduler_loop():
            while self.is_running:
                schedule.run_pending()
                await asyncio.sleep(60)  # Check every minute
        
        return asyncio.create_task(scheduler_loop())
    
    def stop_scheduler(self):
        """Stop the background scheduler."""
        self.is_running = False
        self.logger.info("Scheduler stopped")
    
    def get_schedule_status(self) -> dict:
        """Get current scheduler status and next scheduled tasks."""
        next_runs = []
        for job in schedule.jobs:
            next_runs.append({
                'task': str(job.job_func),
                'next_run': job.next_run,
                'interval': str(job.interval)
            })
        
        return {
            'is_running': self.is_running,
            'last_analysis': {sport.value: timestamp for sport, timestamp in self.last_analysis.items()},
            'last_result_check': self.last_result_check,
            'next_scheduled_tasks': next_runs
        }
    
    async def close(self):
        """Clean up all agents and resources."""
        self.logger.info("Shutting down scheduling agent")
        
        self.stop_scheduler()
        
        # Close all agents
        await self.data_agent.close()
        await self.research_agent.close()
        await self.database_agent.close()
        
        self.logger.info("Scheduling agent shutdown complete")