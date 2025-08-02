"""Core data models for the Verpix betting analysis system."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class Sport(str, Enum):
    """Supported sports for analysis."""
    MLB = "MLB"
    NBA = "NBA"
    NFL = "NFL"


class GameStatus(str, Enum):
    """Game status enumeration."""
    SCHEDULED = "scheduled"
    LIVE = "live"
    COMPLETED = "completed"
    POSTPONED = "postponed"
    CANCELLED = "cancelled"


class OddsType(str, Enum):
    """Types of betting odds."""
    MONEYLINE = "moneyline"
    SPREAD = "spread"
    TOTALS = "totals"
    OVER_UNDER = "over_under"


class PickType(str, Enum):
    """Types of betting picks."""
    MONEYLINE = "moneyline"
    SPREAD = "spread"
    TOTALS = "totals"
    OVER = "over"
    UNDER = "under"


class PickStatus(str, Enum):
    """Status of a betting pick."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    WON = "won"
    LOST = "lost"
    PUSH = "push"
    CANCELLED = "cancelled"


class ConfidenceLevel(str, Enum):
    """Confidence levels for picks (70-95% range)."""
    MEDIUM = "medium"  # 70-79%
    HIGH = "high"      # 80-89%
    VERY_HIGH = "very_high"  # 90-95%


class Team(BaseModel):
    """Team data model."""
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1, max_length=100)
    abbreviation: str = Field(..., min_length=2, max_length=5)
    sport: Sport
    city: Optional[str] = None
    conference: Optional[str] = None
    division: Optional[str] = None
    
    class Config:
        str_strip_whitespace = True


class WeatherConditions(BaseModel):
    """Weather conditions for outdoor games."""
    temperature: Optional[float] = None  # Fahrenheit
    humidity: Optional[float] = None  # Percentage
    wind_speed: Optional[float] = None  # MPH
    wind_direction: Optional[str] = None
    precipitation: Optional[float] = None  # Inches
    conditions: Optional[str] = None  # Clear, Cloudy, Rain, etc.
    impact_score: Optional[float] = Field(None, ge=0, le=10)  # Weather impact on game


class InjuryReport(BaseModel):
    """Player injury information."""
    player_name: str
    team_id: UUID
    injury_type: str
    status: str  # Out, Questionable, Probable, Day-to-Day
    impact_level: str  # High, Medium, Low
    last_updated: datetime
    
    class Config:
        str_strip_whitespace = True


class Game(BaseModel):
    """Game data model."""
    id: UUID = Field(default_factory=uuid4)
    sport: Sport
    home_team_id: UUID
    away_team_id: UUID
    scheduled_time: datetime
    status: GameStatus = GameStatus.SCHEDULED
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    season: str
    week: Optional[int] = None  # For NFL
    venue: Optional[str] = None
    weather: Optional[WeatherConditions] = None
    injury_reports: List[InjuryReport] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    @validator('scheduled_time')
    def validate_scheduled_time(cls, v):
        if v < datetime.now():
            raise ValueError('Scheduled time cannot be in the past')
        return v


class Odds(BaseModel):
    """Betting odds from various sportsbooks."""
    id: UUID = Field(default_factory=uuid4)
    game_id: UUID
    bookmaker: str = Field(..., min_length=1, max_length=50)
    odds_type: OddsType
    home_odds: Optional[Decimal] = None  # American odds format
    away_odds: Optional[Decimal] = None
    over_odds: Optional[Decimal] = None
    under_odds: Optional[Decimal] = None
    spread_home: Optional[Decimal] = None  # Point spread
    spread_away: Optional[Decimal] = None
    total_points: Optional[Decimal] = None  # O/U total
    last_updated: datetime = Field(default_factory=datetime.now)
    
    @validator('home_odds', 'away_odds', 'over_odds', 'under_odds')
    def validate_american_odds(cls, v):
        if v is not None and v == 0:
            raise ValueError('Odds cannot be zero')
        return v


class PickResult(BaseModel):
    """Result of a betting pick."""
    actual_home_score: Optional[int] = None
    actual_away_score: Optional[int] = None
    actual_total: Optional[int] = None
    winning_team: Optional[str] = None
    final_spread: Optional[Decimal] = None
    result_reason: Optional[str] = None


class Pick(BaseModel):
    """AI-generated betting pick."""
    id: UUID = Field(default_factory=uuid4)
    game_id: UUID
    pick_type: PickType
    pick_value: str  # Team name, Over/Under, etc.
    confidence_percentage: float = Field(..., ge=70, le=95)
    confidence_level: ConfidenceLevel
    reasoning: str = Field(..., min_length=10)
    recommended_odds: Optional[Decimal] = None
    best_bookmaker: Optional[str] = None
    status: PickStatus = PickStatus.PENDING
    result: Optional[PickResult] = None
    created_at: datetime = Field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    
    @validator('confidence_level', pre=False, always=True)
    def set_confidence_level(cls, v, values):
        confidence = values.get('confidence_percentage')
        if confidence is None:
            return v
        
        if confidence < 80:
            return ConfidenceLevel.MEDIUM
        elif confidence < 90:
            return ConfidenceLevel.HIGH
        else:
            return ConfidenceLevel.VERY_HIGH
    
    class Config:
        str_strip_whitespace = True


class AnalysisRequest(BaseModel):
    """Request for AI analysis."""
    sport: Sport
    date: Optional[datetime] = None
    specific_games: Optional[List[UUID]] = None
    force_analysis: bool = False
    

class AnalysisResponse(BaseModel):
    """Response from AI analysis."""
    picks: List[Pick]
    games_analyzed: int
    analysis_time: datetime = Field(default_factory=datetime.now)
    model_used: str
    total_confidence_score: float
    
    
class SystemMetrics(BaseModel):
    """System performance metrics."""
    total_picks: int
    wins: int
    losses: int
    pushes: int
    win_rate: float
    average_confidence: float
    picks_by_sport: Dict[Sport, int]
    picks_by_confidence: Dict[ConfidenceLevel, int]
    best_performing_bookmaker: Optional[str] = None
    last_updated: datetime = Field(default_factory=datetime.now)