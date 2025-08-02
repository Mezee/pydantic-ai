# Verpix - Intelligent Sports Betting Analysis System

Verpix is a sophisticated multiagent ecosystem designed to generate, track, and evaluate sports betting picks across MLB, NBA, and NFL using AI-powered analysis.

## 🏗️ Architecture

### Core Multiagent System

- **AI Analysis Agent** - Powered by Claude 3.5 Sonnet for generating high-confidence picks (70-95% confidence)
- **Data Collection Agent** - Integrates with The Odds API for real-time odds and game data
- **Research Agent** - Gathers injury reports and weather conditions using Tavily
- **Database Agent** - Manages PostgreSQL data persistence with comprehensive tracking
- **Notification Agent** - Handles Telegram integration for automated communications
- **Scheduling Agent** - Orchestrates the entire system with automated daily workflows

### Specialized Tools Integration

- **Odds API Tool** - Fetches live sports odds from multiple bookmakers (FanDuel, DraftKings, BetMGM, etc.)
- **Injury Research Tool** - Researches player injuries and health scores using web search
- **Weather Analysis Tool** - Analyzes weather impact for outdoor games (MLB/NFL)
- **Database Tool** - Handles all PostgreSQL operations with optimized queries
- **Telegram Notification Tool** - Sends formatted pick notifications and system updates

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL database
- API keys for Anthropic, The Odds API, Tavily, and Telegram

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd verpix
```

2. Install dependencies:
```bash
pip install -e .
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and database URL
```

4. Initialize the database:
```bash
python -m verpix.database.migrations create
```

### Usage

#### CLI Commands

Start the automated system:
```bash
verpix start
```

Check system status:
```bash
verpix status
```

Run manual analysis:
```bash
verpix analyze MLB --force
```

Send test notification:
```bash
verpix test-notification
```

#### Web Control Panel

Start the web interface:
```bash
uvicorn verpix.web.app:app --host 0.0.0.0 --port 8000
```

Access the dashboard at `http://localhost:8000`

## 🔧 Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@host:port/database

# AI Provider
ANTHROPIC_API_KEY=your_anthropic_api_key

# Sports Data APIs
ODDS_API_KEY=your_odds_api_key
TAVILY_API_KEY=your_tavily_api_key

# Telegram Notifications
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id

# System Settings
ENABLED_SPORTS=MLB,NBA,NFL
DAILY_ANALYSIS_TIME=08:00
RESULT_CHECK_INTERVAL=4
DEMO_MODE=false
```

### Scheduling Configuration

- **Daily Analysis**: 8:00 AM ET (configurable)
- **Result Checking**: Every 4 hours (configurable)
- **Performance Reports**: 8:00 PM ET (configurable)
- **Cleanup Tasks**: Weekly on Sunday at 2:00 AM

## 📊 Features

### AI-Powered Analysis
- Claude 3.5 Sonnet integration for sophisticated game analysis
- Multi-factor analysis including odds, injuries, weather, and trends
- Confidence-based pick generation (70-95% range)
- Automated reasoning and justification for each pick

### Comprehensive Data Collection
- Real-time odds from 9+ major sportsbooks
- Live injury reports and player health tracking
- Weather analysis for outdoor games
- Historical performance tracking

### Advanced Notifications
- Automated Telegram pick distribution
- Real-time result updates and performance metrics
- System health alerts and error notifications
- Customizable notification templates

### Web Control Panel
- Real-time system monitoring dashboard
- Manual analysis triggers
- Performance metrics visualization
- System configuration management

## 🧪 Testing

Run the test suite:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=verpix --cov-report=html
```

Run specific test categories:
```bash
# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# Slow tests
pytest -m slow
```

## 📁 Project Structure

```
verpix/
├── verpix/
│   ├── models/           # Pydantic data models
│   ├── agents/           # Specialized agent implementations
│   ├── tools/            # API integration tools
│   ├── database/         # Database models and migrations
│   ├── web/              # FastAPI web interface
│   ├── utils/            # Utility functions
│   ├── core.py           # Main system orchestrator
│   └── cli.py            # Command-line interface
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── fixtures/         # Test data fixtures
├── docs/                 # Documentation
└── scripts/              # Utility scripts
```

## 🔍 Monitoring

### System Health Checks
- Database connectivity monitoring
- API endpoint health verification
- Notification system testing
- Scheduler status tracking

### Performance Metrics
- Win/loss/push tracking by sport and confidence level
- Average confidence scoring
- Bookmaker performance comparison
- Pick generation statistics

### Logging
- Structured logging with multiple severity levels
- Agent-specific log tracking
- Error aggregation and alerting
- Performance monitoring integration

## 🛡️ Security

- Environment variable-based configuration
- API key encryption and secure storage
- Database connection security
- Input validation and sanitization
- Rate limiting for external API calls

## 📈 Roadmap

### Planned Features
- Additional sports support (NHL, MLS, etc.)
- Advanced machine learning models
- Real-time odds comparison
- Mobile app integration
- Enhanced web dashboard with charts
- Backtesting and simulation tools

### Performance Improvements
- Caching layer for API responses
- Database query optimization
- Parallel processing for analysis
- Memory usage optimization

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -e ".[dev]"

# Set up pre-commit hooks
pre-commit install

# Run tests
pytest

# Run linting
ruff check .

# Format code
black .
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This system is for educational and research purposes only. Sports betting carries inherent risks, and past performance does not guarantee future results. Always bet responsibly and within your means. The developers are not responsible for any financial losses incurred through the use of this system.

## 📞 Support

For support, please:
1. Check the documentation
2. Search existing issues
3. Create a new issue with detailed information
4. Join our community discussions

---

**Verpix** - Intelligent Sports Betting Analysis powered by AI 🤖⚾🏀🏈