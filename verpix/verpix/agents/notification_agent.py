"""Notification Agent - Handles Telegram integration for automated communications."""

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional

from ..models import Pick, Game, Team, SystemMetrics
from ..tools import TelegramNotificationTool


class NotificationAgent:
    """Agent responsible for all notification and communication tasks."""
    
    def __init__(self, telegram_bot_token: str, telegram_chat_id: str, demo_mode: bool = False):
        self.telegram_tool = TelegramNotificationTool(telegram_bot_token, telegram_chat_id, demo_mode)
        self.notification_history = []
    
    async def send_daily_picks_notification(
        self, 
        picks: List[Pick], 
        games: List[Game], 
        teams: List[Team]
    ) -> dict:
        """Send daily picks notification to Telegram channel."""
        if not picks:
            return {'success': True, 'message': 'No picks to send', 'picks_sent': 0}
        
        try:
            result = await self.telegram_tool.send_daily_picks(picks, games, teams)
            
            # Log notification
            self.notification_history.append({
                'type': 'daily_picks',
                'timestamp': datetime.now(),
                'picks_count': len(picks),
                'success': result.success,
                'message_id': result.message_id
            })
            
            return {
                'success': result.success,
                'message_id': result.message_id,
                'error': result.error,
                'picks_sent': len(picks) if result.success else 0
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'picks_sent': 0
            }
    
    async def send_results_notification(
        self, 
        resolved_picks: List[Pick], 
        games: List[Game], 
        teams: List[Team]
    ) -> dict:
        """Send pick results notification."""
        if not resolved_picks:
            return {'success': True, 'message': 'No results to send', 'results_sent': 0}
        
        try:
            result = await self.telegram_tool.send_pick_results(resolved_picks, games, teams)
            
            # Log notification
            self.notification_history.append({
                'type': 'pick_results',
                'timestamp': datetime.now(),
                'results_count': len(resolved_picks),
                'success': result.success,
                'message_id': result.message_id
            })
            
            return {
                'success': result.success,
                'message_id': result.message_id,
                'error': result.error,
                'results_sent': len(resolved_picks) if result.success else 0
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'results_sent': 0
            }
    
    async def send_performance_report(self, metrics: SystemMetrics) -> dict:
        """Send system performance metrics report."""
        try:
            result = await self.telegram_tool.send_system_metrics(metrics)
            
            # Log notification
            self.notification_history.append({
                'type': 'performance_report',
                'timestamp': datetime.now(),
                'success': result.success,
                'message_id': result.message_id
            })
            
            return {
                'success': result.success,
                'message_id': result.message_id,
                'error': result.error
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def send_system_alert(self, alert_type: str, message: str, severity: str = 'info') -> dict:
        """Send system alert or error notification."""
        try:
            # Format alert message
            alert_message = f"🚨 VERPIX {severity.upper()} ALERT\n\n"
            alert_message += f"Type: {alert_type}\n"
            alert_message += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            alert_message += f"Details: {message}"
            
            result = await self.telegram_tool.send_error_notification(alert_message)
            
            # Log notification
            self.notification_history.append({
                'type': 'system_alert',
                'alert_type': alert_type,
                'severity': severity,
                'timestamp': datetime.now(),
                'success': result.success,
                'message_id': result.message_id
            })
            
            return {
                'success': result.success,
                'message_id': result.message_id,
                'error': result.error
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    async def test_notifications(self) -> dict:
        """Test notification system connectivity."""
        try:
            connection_test = await self.telegram_tool.test_connection()
            
            if connection_test:
                return {
                    'success': True,
                    'message': 'Notification system is working correctly',
                    'telegram_connected': True
                }
            else:
                return {
                    'success': False,
                    'message': 'Failed to connect to Telegram',
                    'telegram_connected': False
                }
                
        except Exception as e:
            return {
                'success': False,
                'message': f'Notification test failed: {str(e)}',
                'telegram_connected': False
            }
    
    async def send_startup_notification(self) -> dict:
        """Send system startup notification."""
        startup_message = (
            "🚀 Verpix System Started\n\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            "Status: All systems operational\n"
            "Ready to analyze games and generate picks!"
        )
        
        return await self.send_system_alert('system_startup', startup_message, 'info')
    
    async def send_daily_summary(
        self, 
        picks_generated: int, 
        games_analyzed: int, 
        data_collection_status: dict
    ) -> dict:
        """Send daily system summary."""
        summary_message = (
            f"📊 Daily Verpix Summary - {datetime.now().strftime('%B %d, %Y')}\n\n"
            f"🎯 Picks Generated: {picks_generated}\n"
            f"🏟️ Games Analyzed: {games_analyzed}\n"
            f"📡 Data Collection: {'✅ Success' if data_collection_status.get('success') else '❌ Issues'}\n"
            f"🕐 Analysis Time: {datetime.now().strftime('%I:%M %p ET')}"
        )
        
        return await self.send_system_alert('daily_summary', summary_message, 'info')
    
    def get_notification_history(self, hours: int = 24) -> List[dict]:
        """Get recent notification history."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            notification for notification in self.notification_history
            if notification['timestamp'] > cutoff_time
        ]
    
    def get_notification_stats(self) -> dict:
        """Get notification statistics."""
        total_notifications = len(self.notification_history)
        successful_notifications = len([n for n in self.notification_history if n['success']])
        
        notification_types = {}
        for notification in self.notification_history:
            notification_type = notification['type']
            notification_types[notification_type] = notification_types.get(notification_type, 0) + 1
        
        return {
            'total_notifications': total_notifications,
            'successful_notifications': successful_notifications,
            'success_rate': (successful_notifications / total_notifications * 100) if total_notifications > 0 else 0,
            'notification_types': notification_types,
            'last_notification': self.notification_history[-1]['timestamp'] if self.notification_history else None
        }
    
    async def send_batch_notifications(self, notifications: List[dict]) -> dict:
        """Send multiple notifications in sequence."""
        results = []
        successful = 0
        failed = 0
        
        for notification in notifications:
            try:
                if notification['type'] == 'daily_picks':
                    result = await self.send_daily_picks_notification(
                        notification['picks'],
                        notification['games'],
                        notification['teams']
                    )
                elif notification['type'] == 'results':
                    result = await self.send_results_notification(
                        notification['picks'],
                        notification['games'],
                        notification['teams']
                    )
                elif notification['type'] == 'alert':
                    result = await self.send_system_alert(
                        notification['alert_type'],
                        notification['message'],
                        notification.get('severity', 'info')
                    )
                else:
                    result = {'success': False, 'error': f"Unknown notification type: {notification['type']}"}
                
                results.append(result)
                
                if result['success']:
                    successful += 1
                else:
                    failed += 1
                
                # Small delay between notifications to avoid rate limiting
                await asyncio.sleep(1)
                
            except Exception as e:
                results.append({'success': False, 'error': str(e)})
                failed += 1
        
        return {
            'total_sent': len(notifications),
            'successful': successful,
            'failed': failed,
            'results': results
        }