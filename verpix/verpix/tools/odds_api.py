"""Odds API tool for fetching live sports odds."""

import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

import httpx
from pydantic import BaseModel

from ..models import Game, Odds, OddsType, Sport, Team


class OddsAPIResponse(BaseModel):
    """Response model for odds API data."""
    games: List[Game]
    odds: List[Odds]
    teams: List[Team]


class OddsAPITool:
    """Tool for fetching live sports odds from The Odds API."""
    
    SUPPORTED_BOOKMAKERS = [
        "fanduel", "draftkings", "betmgm", "caesars", "pointsbet",
        "betrivers", "unibet", "williamhill", "bet365"
    ]
    
    SPORT_KEYS = {
        Sport.MLB: "baseball_mlb",
        Sport.NBA: "basketball_nba", 
        Sport.NFL: "americanfootball_nfl"
    }
    
    def __init__(self, api_key: str, demo_mode: bool = False):
        self.api_key = api_key
        self.demo_mode = demo_mode
        self.base_url = "https://api.the-odds-api.com/v4"
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def fetch_games_and_odds(
        self, 
        sport: Sport, 
        date: Optional[datetime] = None
    ) -> OddsAPIResponse:
        """Fetch games and odds for a specific sport."""
        if self.demo_mode:
            return await self._get_mock_data(sport, date)
        
        sport_key = self.SPORT_KEYS.get(sport)
        if not sport_key:
            raise ValueError(f"Unsupported sport: {sport}")
        
        # Fetch odds with multiple markets
        odds_url = f"{self.base_url}/sports/{sport_key}/odds"
        params = {
            "apiKey": self.api_key,
            "regions": "us",
            "markets": "h2h,spreads,totals",  # moneyline, spreads, totals
            "bookmakers": ",".join(self.SUPPORTED_BOOKMAKERS[:5]),  # Limit to top 5
            "oddsFormat": "american",
            "dateFormat": "iso"
        }
        
        if date:
            # Filter for specific date
            start_date = date.strftime("%Y-%m-%dT00:00:00Z")
            end_date = (date + timedelta(days=1)).strftime("%Y-%m-%dT00:00:00Z")
            params["commenceTimeFrom"] = start_date
            params["commenceTimeTo"] = end_date
        
        try:
            response = await self.client.get(odds_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return await self._parse_odds_response(data, sport)
            
        except httpx.HTTPError as e:
            if self.demo_mode:
                return await self._get_mock_data(sport, date)
            raise Exception(f"Failed to fetch odds: {e}")
    
    async def _parse_odds_response(self, data: List[Dict], sport: Sport) -> OddsAPIResponse:
        """Parse the odds API response into our models."""
        games = []
        odds = []
        teams = []
        teams_seen = set()
        
        for game_data in data:
            # Parse game info
            home_team_name = game_data["home_team"]
            away_team_name = game_data["away_team"]
            
            # Create teams if not seen
            home_team = self._create_team_if_new(home_team_name, sport, teams_seen, teams)
            away_team = self._create_team_if_new(away_team_name, sport, teams_seen, teams)
            
            # Create game
            game = Game(
                sport=sport,
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                scheduled_time=datetime.fromisoformat(game_data["commence_time"].replace("Z", "+00:00")),
                season=str(datetime.now().year),
                venue=None
            )
            games.append(game)
            
            # Parse bookmaker odds
            for bookmaker_data in game_data.get("bookmakers", []):
                bookmaker_name = bookmaker_data["title"]
                
                for market_data in bookmaker_data.get("markets", []):
                    market_type = market_data["key"]
                    
                    if market_type == "h2h":  # Moneyline
                        odds_entry = Odds(
                            game_id=game.id,
                            bookmaker=bookmaker_name,
                            odds_type=OddsType.MONEYLINE,
                            last_updated=datetime.fromisoformat(bookmaker_data["last_update"].replace("Z", "+00:00"))
                        )
                        
                        for outcome in market_data["outcomes"]:
                            if outcome["name"] == home_team_name:
                                odds_entry.home_odds = Decimal(str(outcome["price"]))
                            elif outcome["name"] == away_team_name:
                                odds_entry.away_odds = Decimal(str(outcome["price"]))
                        
                        odds.append(odds_entry)
                    
                    elif market_type == "spreads":  # Point spreads
                        odds_entry = Odds(
                            game_id=game.id,
                            bookmaker=bookmaker_name,
                            odds_type=OddsType.SPREAD,
                            last_updated=datetime.fromisoformat(bookmaker_data["last_update"].replace("Z", "+00:00"))
                        )
                        
                        for outcome in market_data["outcomes"]:
                            if outcome["name"] == home_team_name:
                                odds_entry.home_odds = Decimal(str(outcome["price"]))
                                odds_entry.spread_home = Decimal(str(outcome["point"]))
                            elif outcome["name"] == away_team_name:
                                odds_entry.away_odds = Decimal(str(outcome["price"]))
                                odds_entry.spread_away = Decimal(str(outcome["point"]))
                        
                        odds.append(odds_entry)
                    
                    elif market_type == "totals":  # Over/Under
                        odds_entry = Odds(
                            game_id=game.id,
                            bookmaker=bookmaker_name,
                            odds_type=OddsType.TOTALS,
                            last_updated=datetime.fromisoformat(bookmaker_data["last_update"].replace("Z", "+00:00"))
                        )
                        
                        for outcome in market_data["outcomes"]:
                            if outcome["name"] == "Over":
                                odds_entry.over_odds = Decimal(str(outcome["price"]))
                                odds_entry.total_points = Decimal(str(outcome["point"]))
                            elif outcome["name"] == "Under":
                                odds_entry.under_odds = Decimal(str(outcome["price"]))
                        
                        odds.append(odds_entry)
        
        return OddsAPIResponse(games=games, odds=odds, teams=teams)
    
    def _create_team_if_new(self, team_name: str, sport: Sport, teams_seen: set, teams: List[Team]) -> Team:
        """Create a team if it hasn't been seen yet."""
        if team_name not in teams_seen:
            # Generate abbreviation from team name
            abbreviation = self._generate_team_abbreviation(team_name)
            
            team = Team(
                name=team_name,
                abbreviation=abbreviation,
                sport=sport
            )
            teams.append(team)
            teams_seen.add(team_name)
            return team
        else:
            # Find existing team
            return next(t for t in teams if t.name == team_name)
    
    def _generate_team_abbreviation(self, team_name: str) -> str:
        """Generate team abbreviation from full name."""
        # Common abbreviation mappings
        abbreviations = {
            # MLB
            "Arizona Diamondbacks": "ARI", "Atlanta Braves": "ATL", "Baltimore Orioles": "BAL",
            "Boston Red Sox": "BOS", "Chicago Cubs": "CHC", "Chicago White Sox": "CWS",
            "Cincinnati Reds": "CIN", "Cleveland Guardians": "CLE", "Colorado Rockies": "COL",
            "Detroit Tigers": "DET", "Houston Astros": "HOU", "Kansas City Royals": "KC",
            "Los Angeles Angels": "LAA", "Los Angeles Dodgers": "LAD", "Miami Marlins": "MIA",
            "Milwaukee Brewers": "MIL", "Minnesota Twins": "MIN", "New York Mets": "NYM",
            "New York Yankees": "NYY", "Oakland Athletics": "OAK", "Philadelphia Phillies": "PHI",
            "Pittsburgh Pirates": "PIT", "San Diego Padres": "SD", "San Francisco Giants": "SF",
            "Seattle Mariners": "SEA", "St. Louis Cardinals": "STL", "Tampa Bay Rays": "TB",
            "Texas Rangers": "TEX", "Toronto Blue Jays": "TOR", "Washington Nationals": "WSH",
            
            # NBA
            "Atlanta Hawks": "ATL", "Boston Celtics": "BOS", "Brooklyn Nets": "BKN",
            "Charlotte Hornets": "CHA", "Chicago Bulls": "CHI", "Cleveland Cavaliers": "CLE",
            "Dallas Mavericks": "DAL", "Denver Nuggets": "DEN", "Detroit Pistons": "DET",
            "Golden State Warriors": "GSW", "Houston Rockets": "HOU", "Indiana Pacers": "IND",
            "Los Angeles Clippers": "LAC", "Los Angeles Lakers": "LAL", "Memphis Grizzlies": "MEM",
            "Miami Heat": "MIA", "Milwaukee Bucks": "MIL", "Minnesota Timberwolves": "MIN",
            "New Orleans Pelicans": "NOP", "New York Knicks": "NYK", "Oklahoma City Thunder": "OKC",
            "Orlando Magic": "ORL", "Philadelphia 76ers": "PHI", "Phoenix Suns": "PHX",
            "Portland Trail Blazers": "POR", "Sacramento Kings": "SAC", "San Antonio Spurs": "SAS",
            "Toronto Raptors": "TOR", "Utah Jazz": "UTA", "Washington Wizards": "WAS",
            
            # NFL
            "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL",
            "Buffalo Bills": "BUF", "Carolina Panthers": "CAR", "Chicago Bears": "CHI",
            "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL",
            "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
            "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX",
            "Kansas City Chiefs": "KC", "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC",
            "Los Angeles Rams": "LAR", "Miami Dolphins": "MIA", "Minnesota Vikings": "MIN",
            "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
            "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT",
            "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB",
            "Tennessee Titans": "TEN", "Washington Commanders": "WAS"
        }
        
        return abbreviations.get(team_name, team_name[:3].upper())
    
    async def _get_mock_data(self, sport: Sport, date: Optional[datetime] = None) -> OddsAPIResponse:
        """Generate mock data for demo mode."""
        # Mock teams
        if sport == Sport.MLB:
            home_team = Team(name="New York Yankees", abbreviation="NYY", sport=sport)
            away_team = Team(name="Boston Red Sox", abbreviation="BOS", sport=sport)
        elif sport == Sport.NBA:
            home_team = Team(name="Los Angeles Lakers", abbreviation="LAL", sport=sport)
            away_team = Team(name="Boston Celtics", abbreviation="BOS", sport=sport)
        else:  # NFL
            home_team = Team(name="Kansas City Chiefs", abbreviation="KC", sport=sport)
            away_team = Team(name="Buffalo Bills", abbreviation="BUF", sport=sport)
        
        # Mock game
        game_time = date or (datetime.now() + timedelta(hours=2))
        game = Game(
            sport=sport,
            home_team_id=home_team.id,
            away_team_id=away_team.id,
            scheduled_time=game_time,
            season=str(datetime.now().year)
        )
        
        # Mock odds
        mock_odds = [
            Odds(
                game_id=game.id,
                bookmaker="FanDuel",
                odds_type=OddsType.MONEYLINE,
                home_odds=Decimal("-150"),
                away_odds=Decimal("+130")
            ),
            Odds(
                game_id=game.id,
                bookmaker="DraftKings",
                odds_type=OddsType.SPREAD,
                home_odds=Decimal("-110"),
                away_odds=Decimal("-110"),
                spread_home=Decimal("-3.5"),
                spread_away=Decimal("+3.5")
            ),
            Odds(
                game_id=game.id,
                bookmaker="BetMGM",
                odds_type=OddsType.TOTALS,
                over_odds=Decimal("-105"),
                under_odds=Decimal("-115"),
                total_points=Decimal("8.5") if sport == Sport.MLB else Decimal("225.5") if sport == Sport.NBA else Decimal("47.5")
            )
        ]
        
        return OddsAPIResponse(
            games=[game],
            odds=mock_odds,
            teams=[home_team, away_team]
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()