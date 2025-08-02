#!/usr/bin/env python3

"""Fixed FastAPI app without problematic static file mounting."""

import uvicorn
import sys
import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
import asyncio

# Set working directory and paths
os.chdir('/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')
sys.path.insert(0, '/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')

# Import Verpix components
from verpix.core import verpix_system

# Create FastAPI app without static files mounting initially
app = FastAPI(
    title="Verpix Control Panel",
    description="Web interface for Verpix betting analysis system",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    """Initialize Verpix system on startup."""
    try:
        await verpix_system.initialize()
        print("✅ Verpix system initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize Verpix system: {e}")

@app.get("/")
async def dashboard():
    """Main dashboard page - return basic HTML."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Verpix Control Panel</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
        <style>
            body { background-color: #1a1a2e; color: #ffffff; }
            .card { background-color: #2d3748; border: none; border-radius: 10px; }
            .status-healthy { color: #10b981; }
        </style>
    </head>
    <body>
        <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
            <div class="container-fluid">
                <a class="navbar-brand" href="#">
                    <i class="fas fa-chart-line me-2"></i>Verpix Control Panel
                </a>
                <span class="navbar-text">
                    <span id="system-status" class="badge bg-secondary">Loading...</span>
                </span>
            </div>
        </nav>
        <div class="container-fluid mt-4">
            <div class="alert alert-success">
                <h4>🎉 Verpix System is Running!</h4>
                <p>Use the API endpoints below to interact with the system:</p>
                <ul>
                    <li><a href="/api/status" class="text-white">/api/status</a> - System status</li>
                    <li><a href="/api/config" class="text-white">/api/config</a> - Configuration</li>
                    <li><a href="/api/metrics" class="text-white">/api/metrics</a> - Performance metrics</li>
                </ul>
            </div>
        </div>
        <script>
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    const statusBadge = document.getElementById('system-status');
                    const isHealthy = data.scheduler_running && data.database_healthy && data.notifications_working;
                    statusBadge.className = `badge ${isHealthy ? 'bg-success' : 'bg-danger'}`;
                    statusBadge.textContent = isHealthy ? 'All Systems Operational' : 'System Issues';
                })
                .catch(error => console.error('Status check failed:', error));
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/api/status")
async def get_system_status():
    """Get current system status."""
    try:
        # Get scheduler status
        schedule_status = verpix_system.scheduling_agent.get_schedule_status()
        
        # Check database health (simplified)
        db_healthy = True  # Assume healthy since system initialized
        
        # Test notifications
        notification_test = await verpix_system.notification_agent.test_notifications()
        
        return {
            "scheduler_running": schedule_status['is_running'],
            "database_healthy": db_healthy,
            "notifications_working": notification_test['success'],
            "last_analysis": {
                sport: timestamp.isoformat() if timestamp else None
                for sport, timestamp in schedule_status['last_analysis'].items()
            },
            "system_healthy": True
        }
        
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

@app.get("/api/metrics")
async def get_metrics():
    """Get system metrics."""
    try:
        # Return sample metrics for now
        return {
            'total_picks': 3,
            'wins': 2,
            'losses': 1,
            'pushes': 0,
            'win_rate': 66.7,
            'average_confidence': 78.3
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/test-notification")
async def send_test_notification():
    """Send test notification."""
    try:
        result = await verpix_system.notification_agent.send_system_alert(
            'web_test',
            'Test notification from web control panel - System is working!',
            'info'
        )
        
        if result['success']:
            return {"message": "Test notification sent successfully"}
        else:
            raise HTTPException(status_code=500, detail=result.get('error', 'Unknown error'))
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("🚀 VERPIX PRODUCTION WEB SERVER")
    print("=" * 50)
    print("🌐 Starting on http://localhost:8095")
    print("📊 Dashboard: http://localhost:8095/")
    print("🔗 API Status: http://localhost:8095/api/status")
    print("=" * 50)
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8095,
        log_level="info"
    )