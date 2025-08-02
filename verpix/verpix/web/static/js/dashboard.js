// Verpix Dashboard JavaScript

class VerpixDashboard {
    constructor() {
        this.refreshInterval = null;
        this.init();
    }

    init() {
        this.loadSystemStatus();
        this.loadConfig();
        this.loadScheduleInfo();
        this.loadMetrics();
        this.startAutoRefresh();
    }

    async loadSystemStatus() {
        try {
            const response = await fetch('/api/status');
            const data = await response.json();
            
            this.updateSystemStatus(data);
        } catch (error) {
            console.error('Failed to load system status:', error);
            this.showError('Failed to load system status');
        }
    }

    updateSystemStatus(data) {
        // Update main system status badge
        const statusBadge = document.getElementById('system-status');
        const isHealthy = data.scheduler_running && data.database_healthy && data.notifications_working;
        
        statusBadge.className = `badge ${isHealthy ? 'bg-success' : 'bg-danger'}`;
        statusBadge.textContent = isHealthy ? 'All Systems Operational' : 'System Issues Detected';

        // Update individual status indicators
        this.updateStatusIndicator('scheduler', data.scheduler_running);
        this.updateStatusIndicator('database', data.database_healthy);
        this.updateStatusIndicator('notifications', data.notifications_working);

        // Update last analysis times
        if (data.last_analysis) {
            this.updateAnalysisTimes(data.last_analysis);
        }

        // Update metrics if available
        if (data.metrics) {
            this.updateMetricsDisplay(data.metrics);
        }
    }

    updateStatusIndicator(type, isHealthy) {
        const icon = document.getElementById(`${type}-icon`);
        const status = document.getElementById(`${type}-status`);
        
        if (isHealthy) {
            icon.className = `fas fa-${this.getIconName(type)} status-healthy`;
            status.className = 'badge bg-success';
            status.textContent = 'OK';
        } else {
            icon.className = `fas fa-${this.getIconName(type)} status-unhealthy`;
            status.className = 'badge bg-danger';
            status.textContent = 'Error';
        }
    }

    getIconName(type) {
        const icons = {
            scheduler: 'cog',
            database: 'database',
            notifications: 'bell'
        };
        return icons[type] || 'question';
    }

    updateAnalysisTimes(lastAnalysis) {
        const sports = ['MLB', 'NBA', 'NFL'];
        
        sports.forEach(sport => {
            const element = document.getElementById(`${sport.toLowerCase()}-last`);
            const timestamp = lastAnalysis[sport];
            
            if (timestamp) {
                const date = new Date(timestamp);
                element.textContent = this.formatRelativeTime(date);
            } else {
                element.textContent = 'Never';
            }
        });
    }

    updateMetricsDisplay(metrics) {
        document.getElementById('win-rate').textContent = `${metrics.win_rate.toFixed(1)}%`;
        document.getElementById('total-picks').textContent = metrics.total_picks;
    }

    async loadConfig() {
        try {
            const response = await fetch('/api/config');
            const config = await response.json();
            
            document.getElementById('enabled-sports').textContent = config.enabled_sports.join(', ');
            document.getElementById('daily-time').textContent = config.daily_analysis_time;
            document.getElementById('check-interval').textContent = config.result_check_interval;
            document.getElementById('report-time').textContent = config.performance_report_time;
            document.getElementById('demo-mode').textContent = config.demo_mode ? 'Yes' : 'No';
        } catch (error) {
            console.error('Failed to load config:', error);
        }
    }

    async loadScheduleInfo() {
        try {
            const response = await fetch('/api/schedule');
            const schedule = await response.json();
            
            document.getElementById('schedule-status').textContent = 
                schedule.is_running ? 'Running' : 'Stopped';
            
            if (schedule.last_result_check) {
                const date = new Date(schedule.last_result_check);
                document.getElementById('last-result-check').textContent = 
                    this.formatRelativeTime(date);
            }

            // Update next tasks
            const tasksList = document.getElementById('tasks-list');
            tasksList.innerHTML = '';
            
            if (schedule.next_scheduled_tasks.length > 0) {
                schedule.next_scheduled_tasks.forEach(task => {
                    const li = document.createElement('li');
                    const nextRun = task.next_run ? new Date(task.next_run) : null;
                    li.textContent = `${task.task}: ${nextRun ? this.formatDateTime(nextRun) : 'Not scheduled'}`;
                    tasksList.appendChild(li);
                });
            } else {
                const li = document.createElement('li');
                li.textContent = 'No scheduled tasks';
                tasksList.appendChild(li);
            }
        } catch (error) {
            console.error('Failed to load schedule info:', error);
        }
    }

    async loadMetrics() {
        try {
            const response = await fetch('/api/metrics');
            const metrics = await response.json();
            
            this.updateMetricsDisplay(metrics);
        } catch (error) {
            console.error('Failed to load metrics:', error);
        }
    }

    formatRelativeTime(date) {
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        return `${diffDays}d ago`;
    }

    formatDateTime(date) {
        return date.toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    showLoading() {
        const modal = new bootstrap.Modal(document.getElementById('loadingModal'));
        modal.show();
    }

    hideLoading() {
        const modal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
        if (modal) {
            modal.hide();
        }
    }

    showAlert(message, type = 'info') {
        // Remove existing alerts
        const existingAlerts = document.querySelectorAll('.alert-floating');
        existingAlerts.forEach(alert => alert.remove());

        // Create new alert
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show alert-floating`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(alert);

        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    }

    showError(message) {
        this.showAlert(message, 'danger');
    }

    showSuccess(message) {
        this.showAlert(message, 'success');
    }

    startAutoRefresh() {
        // Refresh every 30 seconds
        this.refreshInterval = setInterval(() => {
            this.loadSystemStatus();
        }, 30000);
    }

    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }
}

// Global functions for button clicks
async function runAnalysis(sport = null) {
    const dashboard = window.verpixDashboard;
    dashboard.showLoading();

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                sport: sport,
                force: false
            })
        });

        const result = await response.json();
        
        if (response.ok) {
            dashboard.showSuccess(result.message);
            // Refresh status after a short delay
            setTimeout(() => dashboard.loadSystemStatus(), 2000);
        } else {
            dashboard.showError(result.detail || 'Analysis failed');
        }
    } catch (error) {
        dashboard.showError('Failed to start analysis');
    } finally {
        dashboard.hideLoading();
    }
}

async function testNotification() {
    const dashboard = window.verpixDashboard;
    dashboard.showLoading();

    try {
        const response = await fetch('/api/test-notification', {
            method: 'POST'
        });

        const result = await response.json();
        
        if (response.ok) {
            dashboard.showSuccess(result.message);
        } else {
            dashboard.showError(result.detail || 'Test notification failed');
        }
    } catch (error) {
        dashboard.showError('Failed to send test notification');
    } finally {
        dashboard.hideLoading();
    }
}

async function toggleScheduler() {
    const dashboard = window.verpixDashboard;
    const button = document.getElementById('scheduler-toggle');
    const isRunning = button.textContent === 'Pause';
    
    dashboard.showLoading();

    try {
        const endpoint = isRunning ? '/api/scheduler/stop' : '/api/scheduler/start';
        const response = await fetch(endpoint, { method: 'POST' });
        const result = await response.json();
        
        if (response.ok) {
            dashboard.showSuccess(result.message);
            button.textContent = isRunning ? 'Start' : 'Pause';
            button.className = isRunning ? 'btn btn-success btn-sm' : 'btn btn-warning btn-sm';
            
            // Refresh status
            setTimeout(() => dashboard.loadSystemStatus(), 1000);
        } else {
            dashboard.showError(result.detail || 'Scheduler toggle failed');
        }
    } catch (error) {
        dashboard.showError('Failed to toggle scheduler');
    } finally {
        dashboard.hideLoading();
    }
}

// Initialize dashboard when page loads
document.addEventListener('DOMContentLoaded', function() {
    window.verpixDashboard = new VerpixDashboard();
});

// Clean up when page unloads
window.addEventListener('beforeunload', function() {
    if (window.verpixDashboard) {
        window.verpixDashboard.stopAutoRefresh();
    }
});