"""FastAPI web application for Verpix control panel."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pydantic import BaseModel

from ..core import verpix_system
from ..models import Sport, SystemMetrics


class AnalysisRequest(BaseModel):
    sport: Optional[str] = None
    force: bool = False


class SystemStatusResponse(BaseModel):
    scheduler_running: bool
    database_healthy: bool
    notifications_working: bool
    last_analysis: Dict[str, Optional[str]]
    metrics: Optional[Dict] = None


app = FastAPI(
    title="Verpix Control Panel",
    description="Web interface for Verpix betting analysis system",
    version="1.0.0"
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="verpix/web/static"), name="static")
templates = Jinja2Templates(directory="verpix/web/templates")


@app.on_event("startup")
async def startup_event():
    """Initialize Verpix system on startup."""
    try:
        await verpix_system.initialize()
    except Exception as e:
        print(f"Failed to initialize Verpix system: {e}")


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page."""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/api/status")
async def get_system_status() -> SystemStatusResponse:
    """Get current system status."""
    try:
        # Get scheduler status
        schedule_status = verpix_system.scheduling_agent.get_schedule_status()
        
        # Check database health
        db_health = await verpix_system.database_agent.get_database_health()
        
        # Test notifications
        notification_test = await verpix_system.notification_agent.test_notifications()
        
        # Get metrics
        try:
            metrics = await verpix_system.database_agent.get_performance_metrics()
            metrics_dict = {
                'total_picks': metrics.total_picks,
                'wins': metrics.wins,
                'losses': metrics.losses,
                'pushes': metrics.pushes,
                'win_rate': metrics.win_rate,
                'average_confidence': metrics.average_confidence
            }
        except Exception:
            metrics_dict = None
        
        return SystemStatusResponse(
            scheduler_running=schedule_status['is_running'],
            database_healthy=db_health['status'] == 'healthy',
            notifications_working=notification_test['success'],
            last_analysis={
                sport: timestamp.isoformat() if timestamp else None
                for sport, timestamp in schedule_status['last_analysis'].items()
            },
            metrics=metrics_dict
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
async def run_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Run manual analysis."""
    try:
        sport_enum = None
        if request.sport:
            try:
                sport_enum = Sport(request.sport.upper())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid sport: {request.sport}")
        
        # Run analysis in background
        if sport_enum:
            background_tasks.add_task(
                verpix_system.scheduling_agent.run_manual_analysis,
                sport_enum,
                request.force
            )
            return {"message": f"Analysis started for {sport_enum.value}", "sport": sport_enum.value}
        else:
            background_tasks.add_task(verpix_system.scheduling_agent.run_daily_analysis)
            return {"message": "Full analysis started for all sports", "sport": "all"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/test-notification")
async def send_test_notification():
    """Send test notification."""
    try:
        result = await verpix_system.notification_agent.send_system_alert(
            'web_test',
            'Test notification from web control panel',
            'info'
        )
        
        if result['success']:
            return {"message": "Test notification sent successfully"}
        else:
            raise HTTPException(status_code=500, detail=result['error'])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metrics")
async def get_metrics():
    """Get detailed system metrics."""
    try:
        metrics = await verpix_system.database_agent.get_performance_metrics()
        
        return {
            'total_picks': metrics.total_picks,
            'wins': metrics.wins,
            'losses': metrics.losses,
            'pushes': metrics.pushes,
            'win_rate': metrics.win_rate,
            'average_confidence': metrics.average_confidence,
            'picks_by_sport': {sport.value: count for sport, count in metrics.picks_by_sport.items()},
            'picks_by_confidence': metrics.picks_by_confidence,
            'last_updated': metrics.last_updated.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/recent-picks")
async def get_recent_picks(limit: int = 20):
    """Get recent picks."""
    try:
        # This would fetch recent picks from database
        # For now, return empty list
        return {"picks": [], "message": "Recent picks feature coming soon"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/schedule")
async def get_schedule_info():
    """Get scheduler information."""
    try:
        schedule_status = verpix_system.scheduling_agent.get_schedule_status()
        
        return {
            'is_running': schedule_status['is_running'],
            'last_analysis': {
                sport: timestamp.isoformat() if timestamp else None
                for sport, timestamp in schedule_status['last_analysis'].items()
            },
            'last_result_check': schedule_status['last_result_check'].isoformat() if schedule_status['last_result_check'] else None,
            'next_scheduled_tasks': [
                {
                    'task': task['task'],
                    'next_run': task['next_run'].isoformat() if task['next_run'] else None,
                    'interval': task['interval']
                }
                for task in schedule_status['next_scheduled_tasks']
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scheduler/start")
async def start_scheduler():
    """Start the scheduler."""
    try:
        if not verpix_system.scheduling_agent.is_running:
            verpix_system.scheduling_agent.start_scheduler()
            return {"message": "Scheduler started successfully"}
        else:
            return {"message": "Scheduler is already running"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scheduler/stop")
async def stop_scheduler():
    """Stop the scheduler."""
    try:
        if verpix_system.scheduling_agent.is_running:
            verpix_system.scheduling_agent.stop_scheduler()
            return {"message": "Scheduler stopped successfully"}
        else:
            return {"message": "Scheduler is not running"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config")
async def get_config():
    """Get system configuration."""
    try:
        config = verpix_system.config
        
        return {
            'enabled_sports': [sport.value for sport in config.enabled_sports],
            'daily_analysis_time': config.daily_analysis_time,
            'result_check_interval': config.result_check_interval,
            'performance_report_time': config.performance_report_time,
            'timezone': config.timezone,
            'demo_mode': config.demo_mode
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)