"""Core Verpix system orchestration."""

import asyncio
import os
from datetime import datetime
from typing import List, Optional
from dotenv import load_dotenv

from .models import Sport
from .agents import (
    AIAnalysisAgent,
    DataCollectionAgent,
    ResearchAgent,
    DatabaseAgent,
    NotificationAgent,
    SchedulingAgent,
)
from .agents.scheduling_agent import SchedulingConfig


class VerpixSystem:
    """Main Verpix system orchestrator."""
    
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        # Configuration
        self.config = self._load_config()
        
        # Initialize agents
        self.ai_agent = None
        self.data_agent = None
        self.research_agent = None
        self.database_agent = None
        self.notification_agent = None
        self.scheduling_agent = None
        
        self.initialized = False
    
    def _load_config(self) -> SchedulingConfig:
        """Load configuration from environment variables."""
        enabled_sports_str = os.getenv("ENABLED_SPORTS", "MLB,NBA,NFL")
        enabled_sports = [Sport(sport.strip()) for sport in enabled_sports_str.split(",")]
        
        return SchedulingConfig(
            enabled_sports=enabled_sports,
            daily_analysis_time=os.getenv("DAILY_ANALYSIS_TIME", "08:00"),
            result_check_interval=int(os.getenv("RESULT_CHECK_INTERVAL", "4")),
            performance_report_time=os.getenv("PERFORMANCE_REPORT_TIME", "20:00"),
            timezone=os.getenv("TIMEZONE", "US/Eastern"),
            demo_mode=os.getenv("DEMO_MODE", "False").lower() == "true"
        )
    
    async def initialize(self):
        """Initialize all system components."""
        if self.initialized:
            return
        
        try:
            # Initialize agents
            self.ai_agent = AIAnalysisAgent(
                anthropic_api_key=os.getenv("ANTHROPIC_API_KEY")
            )
            
            self.data_agent = DataCollectionAgent(
                odds_api_key=os.getenv("ODDS_API_KEY"),
                demo_mode=self.config.demo_mode
            )
            
            self.research_agent = ResearchAgent(
                tavily_api_key=os.getenv("TAVILY_API_KEY"),
                demo_mode=self.config.demo_mode
            )
            
            self.database_agent = DatabaseAgent(
                database_url=os.getenv("DATABASE_URL")
            )
            
            self.notification_agent = NotificationAgent(
                telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
                telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID"),
                demo_mode=self.config.demo_mode
            )
            
            self.scheduling_agent = SchedulingAgent(
                config=self.config,
                ai_agent=self.ai_agent,
                data_agent=self.data_agent,
                research_agent=self.research_agent,
                database_agent=self.database_agent,
                notification_agent=self.notification_agent
            )
            
            # Initialize scheduling agent (which initializes others)
            await self.scheduling_agent.initialize()
            
            self.initialized = True
            print("✅ Verpix system initialized successfully")
            
        except Exception as e:
            print(f"❌ Failed to initialize Verpix system: {e}")
            raise
    
    async def start(self):
        """Start the Verpix system."""
        if not self.initialized:
            await self.initialize()
        
        print("🚀 Starting Verpix automated betting analysis system...")
        
        # Start the scheduler
        scheduler_task = self.scheduling_agent.start_scheduler()
        
        print("📅 Scheduler started - system is now running automatically")
        print("🎯 Daily analysis scheduled for", self.config.daily_analysis_time)
        print("🔄 Result checking every", self.config.result_check_interval, "hours")
        print("📊 Performance reports at", self.config.performance_report_time)
        print("\nPress Ctrl+C to stop the system")
        
        try:
            # Keep the system running
            await scheduler_task
        except KeyboardInterrupt:
            print("\n🛑 Shutdown requested...")
            await self.stop()
    
    async def stop(self):
        """Stop the Verpix system."""
        print("🔄 Shutting down Verpix system...")
        
        if self.scheduling_agent:
            await self.scheduling_agent.close()
        
        print("✅ Verpix system stopped")
    
    async def run_manual_analysis(self, sport: Optional[Sport] = None, force: bool = False):
        """Run manual analysis for specific sport or all sports."""
        if not self.initialized:
            await self.initialize()
        
        if sport:
            print(f"🔍 Running manual analysis for {sport.value}...")
            result = await self.scheduling_agent.run_manual_analysis(sport, force)
            print(f"✅ Analysis complete: {result}")
        else:
            print("🔍 Running manual analysis for all enabled sports...")
            result = await self.scheduling_agent.run_daily_analysis()
            print(f"✅ Analysis complete: {result}")
    
    async def check_system_status(self):
        """Check and display system status."""
        if not self.initialized:
            await self.initialize()
        
        print("📊 Verpix System Status")
        print("=" * 50)
        
        # Scheduler status
        schedule_status = self.scheduling_agent.get_schedule_status()
        print(f"🔄 Scheduler Running: {'✅' if schedule_status['is_running'] else '❌'}")
        
        # Database health
        db_health = await self.database_agent.get_database_health()
        print(f"🗄️  Database Health: {'✅' if db_health['status'] == 'healthy' else '❌'}")
        
        # Notification system
        notification_test = await self.notification_agent.test_notifications()
        print(f"📱 Notifications: {'✅' if notification_test['success'] else '❌'}")
        
        # Performance metrics
        try:
            metrics = await self.database_agent.get_performance_metrics()
            print(f"🎯 Total Picks: {metrics.total_picks}")
            print(f"🏆 Win Rate: {metrics.win_rate:.1f}%")
            print(f"📈 Average Confidence: {metrics.average_confidence:.1f}%")
        except Exception as e:
            print(f"📊 Metrics: Error - {e}")
        
        # Last analysis times
        if schedule_status['last_analysis']:
            print("\n🕐 Last Analysis Times:")
            for sport, timestamp in schedule_status['last_analysis'].items():
                print(f"   {sport}: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        
        print("\n✅ Status check complete")
    
    async def send_test_notification(self):
        """Send a test notification."""
        if not self.initialized:
            await self.initialize()
        
        result = await self.notification_agent.send_system_alert(
            'test_notification',
            'This is a test notification from Verpix system',
            'info'
        )
        
        if result['success']:
            print("✅ Test notification sent successfully")
        else:
            print(f"❌ Failed to send test notification: {result['error']}")
    
    def get_config_summary(self):
        """Display current configuration."""
        print("⚙️  Verpix Configuration")
        print("=" * 30)
        print(f"Enabled Sports: {[sport.value for sport in self.config.enabled_sports]}")
        print(f"Daily Analysis: {self.config.daily_analysis_time}")
        print(f"Result Checks: Every {self.config.result_check_interval} hours")
        print(f"Reports: {self.config.performance_report_time}")
        print(f"Timezone: {self.config.timezone}")
        print(f"Demo Mode: {self.config.demo_mode}")
        
        # Environment check
        print("\n🔑 API Keys Configured:")
        print(f"   Anthropic: {'✅' if os.getenv('ANTHROPIC_API_KEY') else '❌'}")
        print(f"   Odds API: {'✅' if os.getenv('ODDS_API_KEY') else '❌'}")
        print(f"   Tavily: {'✅' if os.getenv('TAVILY_API_KEY') else '❌'}")
        print(f"   Telegram: {'✅' if os.getenv('TELEGRAM_BOT_TOKEN') else '❌'}")
        print(f"   Database: {'✅' if os.getenv('DATABASE_URL') else '❌'}")


# Global system instance
verpix_system = VerpixSystem()