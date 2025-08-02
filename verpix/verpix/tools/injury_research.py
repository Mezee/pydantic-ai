"""Injury research tool for analyzing player injuries and team health."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

import httpx
from pydantic import BaseModel
from tavily import TavilyClient

from ..models import InjuryReport, Sport, Team


class TeamHealthScore(BaseModel):
    """Overall team health assessment."""
    team_id: UUID
    health_score: float  # 0-10 scale, 10 being perfectly healthy
    key_injuries: List[InjuryReport]
    impact_assessment: str
    last_updated: datetime


class InjuryResearchTool:
    """Tool for researching player injuries and their impact on games."""
    
    def __init__(self, tavily_api_key: str, demo_mode: bool = False):
        self.tavily_client = TavilyClient(api_key=tavily_api_key)
        self.demo_mode = demo_mode
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def research_team_injuries(
        self, 
        team: Team, 
        date: Optional[datetime] = None
    ) -> TeamHealthScore:
        """Research current injuries for a specific team."""
        if self.demo_mode:
            return await self._get_mock_injury_data(team)
        
        search_date = date or datetime.now()
        sport_name = self._get_sport_full_name(team.sport)
        
        # Search for recent injury reports
        query = f"{team.name} {sport_name} injuries injury report {search_date.strftime('%B %Y')}"
        
        try:
            # Use Tavily for web search
            search_results = self.tavily_client.search(
                query=query,
                search_depth="advanced",
                max_results=10,
                include_domains=["espn.com", "nfl.com", "nba.com", "mlb.com", "yahoo.com", "cbssports.com"]
            )
            
            injuries = await self._parse_injury_information(search_results, team)
            health_score = self._calculate_health_score(injuries)
            impact_assessment = self._generate_impact_assessment(injuries, team.sport)
            
            return TeamHealthScore(
                team_id=team.id,
                health_score=health_score,
                key_injuries=injuries,
                impact_assessment=impact_assessment,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            # Fallback to mock data if research fails
            return await self._get_mock_injury_data(team)
    
    async def research_game_injury_impact(
        self, 
        home_team: Team, 
        away_team: Team,
        game_date: datetime
    ) -> Dict[str, TeamHealthScore]:
        """Research injury impact for both teams in a game."""
        tasks = [
            self.research_team_injuries(home_team, game_date),
            self.research_team_injuries(away_team, game_date)
        ]
        
        home_health, away_health = await asyncio.gather(*tasks)
        
        return {
            "home": home_health,
            "away": away_health
        }
    
    def _get_sport_full_name(self, sport: Sport) -> str:
        """Get full sport name for search queries."""
        return {
            Sport.MLB: "baseball MLB",
            Sport.NBA: "basketball NBA",
            Sport.NFL: "football NFL"
        }.get(sport, str(sport))
    
    async def _parse_injury_information(
        self, 
        search_results: Dict, 
        team: Team
    ) -> List[InjuryReport]:
        """Parse injury information from search results."""
        injuries = []
        
        for result in search_results.get("results", []):
            content = result.get("content", "")
            title = result.get("title", "")
            
            # Look for injury keywords and player names
            injury_indicators = [
                "injured", "injury", "out", "questionable", "doubtful", 
                "probable", "day-to-day", "placed on", "activated from",
                "disabled list", "injury list", "reserve", "IR"
            ]
            
            status_keywords = {
                "out": "Out",
                "questionable": "Questionable", 
                "doubtful": "Doubtful",
                "probable": "Probable",
                "day-to-day": "Day-to-Day",
                "ir": "Out",
                "injured reserve": "Out",
                "disabled list": "Out"
            }
            
            # Extract potential injury information
            text = (title + " " + content).lower()
            
            if any(indicator in text for indicator in injury_indicators):
                # This is a simplified parser - in production, you'd want more sophisticated NLP
                injury = InjuryReport(
                    player_name=self._extract_player_name(text, team),
                    team_id=team.id,
                    injury_type=self._extract_injury_type(text),
                    status=self._extract_status(text, status_keywords),
                    impact_level=self._assess_impact_level(text, team.sport),
                    last_updated=datetime.now()
                )
                
                if injury.player_name:  # Only add if we found a player name
                    injuries.append(injury)
        
        return injuries[:5]  # Limit to top 5 injuries
    
    def _extract_player_name(self, text: str, team: Team) -> Optional[str]:
        """Extract player name from injury text (simplified)."""
        # This is a basic implementation - would need sport-specific rosters for accuracy
        common_names = [
            "john", "mike", "david", "chris", "matt", "ryan", "kevin", "james",
            "alex", "steve", "tom", "joe", "dan", "brian", "jason", "nick"
        ]
        
        words = text.split()
        for i, word in enumerate(words):
            if word.lower() in common_names and i + 1 < len(words):
                # Look for capitalized words that might be names
                next_word = words[i + 1]
                if next_word.isalpha() and len(next_word) > 2:
                    return f"{word.title()} {next_word.title()}"
        
        return "Player"  # Fallback
    
    def _extract_injury_type(self, text: str) -> str:
        """Extract type of injury from text."""
        injury_types = {
            "knee": "Knee",
            "ankle": "Ankle", 
            "shoulder": "Shoulder",
            "hamstring": "Hamstring",
            "concussion": "Concussion",
            "back": "Back",
            "wrist": "Wrist",
            "elbow": "Elbow",
            "hip": "Hip",
            "quad": "Quadriceps",
            "calf": "Calf",
            "achilles": "Achilles"
        }
        
        for keyword, injury_type in injury_types.items():
            if keyword in text:
                return injury_type
        
        return "General"
    
    def _extract_status(self, text: str, status_keywords: Dict[str, str]) -> str:
        """Extract injury status from text."""
        for keyword, status in status_keywords.items():
            if keyword in text:
                return status
        
        return "Questionable"  # Default
    
    def _assess_impact_level(self, text: str, sport: Sport) -> str:
        """Assess the impact level of an injury."""
        high_impact_keywords = [
            "out", "ir", "season", "surgery", "torn", "fracture", 
            "star", "key", "starter", "captain", "mvp"
        ]
        
        if any(keyword in text for keyword in high_impact_keywords):
            return "High"
        elif "questionable" in text or "probable" in text:
            return "Medium"
        else:
            return "Low"
    
    def _calculate_health_score(self, injuries: List[InjuryReport]) -> float:
        """Calculate overall team health score (0-10)."""
        if not injuries:
            return 10.0
        
        base_score = 10.0
        
        for injury in injuries:
            impact_penalty = {
                "High": 2.5,
                "Medium": 1.5,
                "Low": 0.5
            }.get(injury.impact_level, 1.0)
            
            status_multiplier = {
                "Out": 1.0,
                "Doubtful": 0.8,
                "Questionable": 0.6,
                "Probable": 0.3,
                "Day-to-Day": 0.4
            }.get(injury.status, 0.5)
            
            base_score -= (impact_penalty * status_multiplier)
        
        return max(0.0, base_score)
    
    def _generate_impact_assessment(self, injuries: List[InjuryReport], sport: Sport) -> str:
        """Generate textual assessment of injury impact."""
        if not injuries:
            return "Team appears to be at full health with no significant injury concerns."
        
        high_impact = [i for i in injuries if i.impact_level == "High"]
        medium_impact = [i for i in injuries if i.impact_level == "Medium"]
        
        if high_impact:
            key_players = ", ".join([i.player_name for i in high_impact[:2]])
            return f"Significant injury concerns with key players {key_players} potentially unavailable. This could materially impact team performance."
        elif medium_impact:
            return f"Moderate injury concerns with {len(medium_impact)} players questionable. Monitor status closer to game time."
        else:
            return "Minor injury concerns that are unlikely to significantly impact team performance."
    
    async def _get_mock_injury_data(self, team: Team) -> TeamHealthScore:
        """Generate mock injury data for demo mode."""
        # Generate realistic mock injuries based on sport
        mock_injuries = []
        
        if team.sport == Sport.NFL:
            mock_injuries = [
                InjuryReport(
                    player_name="Star Quarterback",
                    team_id=team.id,
                    injury_type="Shoulder",
                    status="Questionable",
                    impact_level="High",
                    last_updated=datetime.now()
                ),
                InjuryReport(
                    player_name="Running Back",
                    team_id=team.id,
                    injury_type="Hamstring",
                    status="Probable",
                    impact_level="Medium",
                    last_updated=datetime.now()
                )
            ]
        elif team.sport == Sport.NBA:
            mock_injuries = [
                InjuryReport(
                    player_name="Point Guard",
                    team_id=team.id,
                    injury_type="Ankle",
                    status="Day-to-Day",
                    impact_level="Medium",
                    last_updated=datetime.now()
                )
            ]
        else:  # MLB
            mock_injuries = [
                InjuryReport(
                    player_name="Starting Pitcher",
                    team_id=team.id,
                    injury_type="Elbow",
                    status="Out",
                    impact_level="High",
                    last_updated=datetime.now()
                )
            ]
        
        health_score = self._calculate_health_score(mock_injuries)
        impact_assessment = self._generate_impact_assessment(mock_injuries, team.sport)
        
        return TeamHealthScore(
            team_id=team.id,
            health_score=health_score,
            key_injuries=mock_injuries,
            impact_assessment=impact_assessment,
            last_updated=datetime.now()
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()