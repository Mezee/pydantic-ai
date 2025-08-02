"""Telegram notification tool for automated pick distribution."""

import asyncio
from datetime import datetime
from typing import List, Optional

from telegram import Bot
from telegram.error import TelegramError
from pydantic import BaseModel

from ..models import Pick, Game, Team, SystemMetrics, ConfidenceLevel


class NotificationResult(BaseModel):
    """Result of sending a notification."""
    success: bool
    message_id: Optional[int] = None
    error: Optional[str] = None


class TelegramNotificationTool:
    """Tool for sending pick notifications and updates via Telegram."""
    
    def __init__(self, bot_token: str, chat_id: str, demo_mode: bool = False):
        self.bot = Bot(token=bot_token)
        self.chat_id = chat_id
        self.demo_mode = demo_mode
    
    async def send_daily_picks(
        self, 
        picks: List[Pick], 
        games: List[Game], 
        teams: List[Team]
    ) -> NotificationResult:
        """Send daily picks notification."""
        if not picks:
            return NotificationResult(success=True, message_id=None)
        
        # Group picks by sport
        picks_by_sport = {}
        for pick in picks:
            game = next((g for g in games if g.id == pick.game_id), None)
            if game:
                sport = game.sport.value
                if sport not in picks_by_sport:
                    picks_by_sport[sport] = []
                picks_by_sport[sport].append((pick, game))
        
        # Create team lookup
        team_lookup = {team.id: team for team in teams}
        
        message = self._format_daily_picks_message(picks_by_sport, team_lookup)
        
        if self.demo_mode:
            print(f"Demo mode - would send: {message}")
            return NotificationResult(success=True, message_id=12345)
        
        try:
            result = await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='HTML'
            )
            return NotificationResult(success=True, message_id=result.message_id)
        except TelegramError as e:
            return NotificationResult(success=False, error=str(e))
    
    async def send_pick_results(
        self, 
        resolved_picks: List[Pick], 
        games: List[Game], 
        teams: List[Team]
    ) -> NotificationResult:
        """Send pick results notification."""
        if not resolved_picks:
            return NotificationResult(success=True, message_id=None)
        
        # Create team lookup
        team_lookup = {team.id: team for team in teams}
        
        message = self._format_results_message(resolved_picks, games, team_lookup)
        
        if self.demo_mode:
            print(f"Demo mode - would send: {message}")
            return NotificationResult(success=True, message_id=12346)
        
        try:
            result = await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='HTML'
            )
            return NotificationResult(success=True, message_id=result.message_id)
        except TelegramError as e:
            return NotificationResult(success=False, error=str(e))
    
    async def send_system_metrics(self, metrics: SystemMetrics) -> NotificationResult:
        """Send system performance metrics."""
        message = self._format_metrics_message(metrics)
        
        if self.demo_mode:
            print(f"Demo mode - would send: {message}")
            return NotificationResult(success=True, message_id=12347)
        
        try:
            result = await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='HTML'
            )
            return NotificationResult(success=True, message_id=result.message_id)
        except TelegramError as e:
            return NotificationResult(success=False, error=str(e))
    
    def _format_daily_picks_message(self, picks_by_sport: dict, team_lookup: dict) -> str:
        """Format daily picks into a Telegram message."""
        lines = [
            "🎯 <b>Verpix Daily Picks</b>",
            f"📅 {datetime.now().strftime('%A, %B %d, %Y')}\n"
        ]
        
        for sport, sport_picks in picks_by_sport.items():
            lines.append(f"🏆 <b>{sport}</b>")
            lines.append("─" * 25)
            
            for pick, game in sport_picks:
                home_team = team_lookup.get(game.home_team_id)
                away_team = team_lookup.get(game.away_team_id)
                
                if not home_team or not away_team:
                    continue
                
                # Format game info
                game_time = game.scheduled_time.strftime("%I:%M %p ET")
                lines.append(f"🕐 {game_time}")
                lines.append(f"🏠 {home_team.name} vs {away_team.name}")
                
                # Format pick
                confidence_emoji = self._get_confidence_emoji(pick.confidence_level)
                pick_emoji = self._get_pick_emoji(pick.pick_type.value)
                
                lines.append(f"{pick_emoji} <b>{pick.pick_value}</b>")
                lines.append(f"{confidence_emoji} {pick.confidence_percentage:.1f}% confidence")
                
                if pick.best_bookmaker and pick.recommended_odds:
                    lines.append(f"💰 Best odds: {pick.recommended_odds} ({pick.best_bookmaker})")
                
                # Add reasoning (truncated)
                reasoning = pick.reasoning[:100] + "..." if len(pick.reasoning) > 100 else pick.reasoning
                lines.append(f"📊 {reasoning}")
                lines.append("")
        
        lines.append("🤖 <i>Generated by Verpix AI</i>")
        lines.append("⚠️ <i>Bet responsibly. Past performance doesn't guarantee future results.</i>")
        
        return "\n".join(lines)
    
    def _format_results_message(self, picks: List[Pick], games: List[Game], team_lookup: dict) -> str:
        """Format pick results into a Telegram message."""
        wins = [p for p in picks if p.status.value == 'won']
        losses = [p for p in picks if p.status.value == 'lost']
        pushes = [p for p in picks if p.status.value == 'push']
        
        lines = [
            "📈 <b>Verpix Pick Results</b>",
            f"📅 {datetime.now().strftime('%B %d, %Y')}\n"
        ]
        
        # Summary
        total = len(picks)
        win_rate = (len(wins) / total * 100) if total > 0 else 0
        
        lines.append(f"📊 <b>Summary</b>")
        lines.append(f"✅ Wins: {len(wins)}")
        lines.append(f"❌ Losses: {len(losses)}")
        lines.append(f"➖ Pushes: {len(pushes)}")
        lines.append(f"📈 Win Rate: {win_rate:.1f}%\n")
        
        # Detailed results
        if wins:
            lines.append("✅ <b>WINS</b>")
            for pick in wins:
                game = next((g for g in games if g.id == pick.game_id), None)
                if game:
                    home_team = team_lookup.get(game.home_team_id)
                    away_team = team_lookup.get(game.away_team_id)
                    if home_team and away_team:
                        lines.append(f"• {pick.pick_value} - {home_team.abbreviation} vs {away_team.abbreviation}")
            lines.append("")
        
        if losses:
            lines.append("❌ <b>LOSSES</b>")
            for pick in losses:
                game = next((g for g in games if g.id == pick.game_id), None)
                if game:
                    home_team = team_lookup.get(game.home_team_id)
                    away_team = team_lookup.get(game.away_team_id)
                    if home_team and away_team:
                        lines.append(f"• {pick.pick_value} - {home_team.abbreviation} vs {away_team.abbreviation}")
            lines.append("")
        
        lines.append("🤖 <i>Verpix AI Results</i>")
        
        return "\n".join(lines)
    
    def _format_metrics_message(self, metrics: SystemMetrics) -> str:
        """Format system metrics into a Telegram message."""
        lines = [
            "📊 <b>Verpix Performance Metrics</b>",
            f"📅 Updated: {metrics.last_updated.strftime('%B %d, %Y at %I:%M %p')}\n"
        ]
        
        # Overall performance
        lines.append("🎯 <b>Overall Performance</b>")
        lines.append(f"📈 Total Picks: {metrics.total_picks}")
        lines.append(f"✅ Wins: {metrics.wins}")
        lines.append(f"❌ Losses: {metrics.losses}")
        lines.append(f"➖ Pushes: {metrics.pushes}")
        lines.append(f"🏆 Win Rate: {metrics.win_rate:.1f}%")
        lines.append(f"🎯 Avg Confidence: {metrics.average_confidence:.1f}%\n")
        
        # Sport breakdown
        if metrics.picks_by_sport:
            lines.append("🏆 <b>By Sport</b>")
            for sport, count in metrics.picks_by_sport.items():
                lines.append(f"• {sport.value}: {count} picks")
            lines.append("")
        
        # Confidence breakdown
        if metrics.picks_by_confidence:
            lines.append("🎯 <b>By Confidence Level</b>")
            for confidence, count in metrics.picks_by_confidence.items():
                lines.append(f"• {confidence.replace('_', ' ').title()}: {count} picks")
            lines.append("")
        
        if metrics.best_performing_bookmaker:
            lines.append(f"💰 <b>Best Bookmaker:</b> {metrics.best_performing_bookmaker}")
        
        lines.append("🤖 <i>Verpix AI Analytics</i>")
        
        return "\n".join(lines)
    
    def _get_confidence_emoji(self, confidence_level: ConfidenceLevel) -> str:
        """Get emoji for confidence level."""
        return {
            ConfidenceLevel.MEDIUM: "🟡",
            ConfidenceLevel.HIGH: "🟠", 
            ConfidenceLevel.VERY_HIGH: "🔴"
        }.get(confidence_level, "⚪")
    
    def _get_pick_emoji(self, pick_type: str) -> str:
        """Get emoji for pick type."""
        return {
            "moneyline": "💰",
            "spread": "📊",
            "totals": "📈",
            "over": "⬆️",
            "under": "⬇️"
        }.get(pick_type, "🎯")
    
    async def send_error_notification(self, error_message: str) -> NotificationResult:
        """Send error notification to admin."""
        message = f"⚠️ <b>Verpix System Error</b>\n\n{error_message}"
        
        if self.demo_mode:
            print(f"Demo mode - would send error: {message}")
            return NotificationResult(success=True, message_id=12348)
        
        try:
            result = await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='HTML'
            )
            return NotificationResult(success=True, message_id=result.message_id)
        except TelegramError as e:
            return NotificationResult(success=False, error=str(e))
    
    async def test_connection(self) -> bool:
        """Test Telegram bot connection."""
        if self.demo_mode:
            return True
        
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text="🤖 Verpix system test - connection successful!"
            )
            return True
        except TelegramError:
            return False