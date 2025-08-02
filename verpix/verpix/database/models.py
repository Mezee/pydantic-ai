"""SQLAlchemy database models for Verpix."""

from datetime import datetime
from decimal import Decimal
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Column, String, Integer, DateTime, Text, Numeric, 
    ForeignKey, Boolean, JSON, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

from ..models import Sport, GameStatus, OddsType, PickType, PickStatus, ConfidenceLevel

Base = declarative_base()


class Team(Base):
    """Team database model."""
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    abbreviation = Column(String(5), nullable=False)
    sport = Column(SQLEnum(Sport), nullable=False)
    city = Column(String(50))
    conference = Column(String(50))
    division = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationships
    home_games = relationship("Game", foreign_keys="Game.home_team_id", back_populates="home_team")
    away_games = relationship("Game", foreign_keys="Game.away_team_id", back_populates="away_team")
    injury_reports = relationship("InjuryReport", back_populates="team")
    
    def __repr__(self):
        return f"<Team(name='{self.name}', sport='{self.sport}')>"


class Game(Base):
    """Game database model."""
    __tablename__ = "games"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(255), unique=True, nullable=False)
    sport = Column(String(20), nullable=False)
    home_team = Column(String(100), nullable=False)
    away_team = Column(String(100), nullable=False)
    commence_time = Column(DateTime, nullable=False)
    status = Column(String(20), default='scheduled')
    home_score = Column(Integer)
    away_score = Column(Integer)
    last_updated = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationships
    picks = relationship("Pick", back_populates="game")
    
    def __repr__(self):
        return f"<Game(sport='{self.sport}', scheduled_time='{self.scheduled_time}')>"


class Odds(Base):
    """Betting odds database model."""
    __tablename__ = "odds"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(255), nullable=False)
    bookmaker = Column(String(50), nullable=False)
    odds_type = Column(SQLEnum(OddsType), nullable=False)
    home_odds = Column(Numeric(8, 2))  # American odds format  
    away_odds = Column(Numeric(8, 2))
    over_odds = Column(Numeric(8, 2))
    under_odds = Column(Numeric(8, 2))
    spread_home = Column(Numeric(5, 1))  # Point spread
    spread_away = Column(Numeric(5, 1))
    total_points = Column(Numeric(5, 1))  # O/U total
    last_updated = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<Odds(bookmaker='{self.bookmaker}', odds_type='{self.odds_type}')>"


class Pick(Base):
    """AI-generated betting pick database model."""
    __tablename__ = "picks"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(255), nullable=False)
    sport = Column(String(20), nullable=False)
    pick_type = Column(String(20), nullable=False)  # h2h, spreads, totals
    pick_description = Column(Text, nullable=False)
    confidence_score = Column(Integer, nullable=False)
    best_bookmaker = Column(String(50), nullable=False)
    odds = Column(String(20), nullable=False)
    reasoning = Column(Text)
    result = Column(String(10))  # win, loss, push, null
    actual_score = Column(String(50))  # e.g., "Yankees: 5 - Red Sox: 3"
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime)
    
    # Relationships
    game = relationship("Game", back_populates="picks")
    
    def __repr__(self):
        return f"<Pick(pick_type='{self.pick_type}', pick_value='{self.pick_value}', confidence={self.confidence_percentage}%)>"


class InjuryReport(Base):
    """Player injury report database model."""
    __tablename__ = "injury_reports"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    player_name = Column(String(100), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    injury_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)  # Out, Questionable, Probable, Day-to-Day
    impact_level = Column(String(10), nullable=False)  # High, Medium, Low
    last_updated = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationships
    team = relationship("Team", back_populates="injury_reports")
    
    def __repr__(self):
        return f"<InjuryReport(player='{self.player_name}', injury='{self.injury_type}', status='{self.status}')>"


class SystemLog(Base):
    """System activity log database model."""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now)
    level = Column(String(10), nullable=False)  # INFO, WARNING, ERROR, CRITICAL
    component = Column(String(50), nullable=False)  # ai_agent, data_agent, etc.
    message = Column(Text, nullable=False)
    details = Column(JSON)  # Additional structured data
    
    def __repr__(self):
        return f"<SystemLog(level='{self.level}', component='{self.component}', timestamp='{self.timestamp}')>"


class PerformanceMetric(Base):
    """Performance metrics database model."""
    __tablename__ = "performance_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, nullable=False)
    sport = Column(SQLEnum(Sport))
    total_picks = Column(Integer, default=0)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    pushes = Column(Integer, default=0)
    win_rate = Column(Numeric(5, 2), default=0.0)
    average_confidence = Column(Numeric(5, 2), default=0.0)
    metrics_data = Column(JSON)  # Additional metrics data
    created_at = Column(DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<PerformanceMetric(date='{self.date}', sport='{self.sport}', win_rate={self.win_rate}%)>"


class NotificationLog(Base):
    """Notification log database model."""
    __tablename__ = "notification_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now)
    notification_type = Column(String(50), nullable=False)  # daily_picks, results, alerts
    channel = Column(String(20), nullable=False)  # telegram, email, etc.
    recipient = Column(String(100))
    message_id = Column(String(100))  # External message ID
    success = Column(Boolean, nullable=False)
    error_message = Column(Text)
    notification_data = Column(JSON)
    
    def __repr__(self):
        return f"<NotificationLog(type='{self.notification_type}', success={self.success})>"