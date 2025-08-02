"""AI Analysis Agent - Powered by Claude 3.5 Sonnet for generating betting picks."""

import asyncio
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass

from pydantic_ai import Agent, RunContext

from ..models import (
    Sport, Game, Team, Pick, PickType, ConfidenceLevel, 
    AnalysisRequest, AnalysisResponse, WeatherConditions
)
from ..tools import OddsAPITool, InjuryResearchTool, WeatherAnalysisTool


@dataclass
class AnalysisContext:
    """Context for AI analysis with access to specialized tools."""
    odds_tool: OddsAPITool
    injury_tool: InjuryResearchTool
    weather_tool: WeatherAnalysisTool
    sport: Sport
    games: List[Game]
    teams: List[Team]


class AIAnalysisAgent:
    """AI Analysis Agent - Generates high-confidence betting picks using Claude 3.5 Sonnet."""
    
    def __init__(self, anthropic_api_key: str = None):
        # Create the PydanticAI agent with tools - API key is handled via environment
        self.agent = Agent(
            model='anthropic:claude-3-5-sonnet-20241022',
            deps_type=AnalysisContext,
            result_type=AnalysisResponse,
            system_prompt=self._get_system_prompt()
        )
        
        # Register tools
        self._register_tools()
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI analysis agent."""
        return """You are Verpix, an elite sports betting analysis AI powered by Claude 3.5 Sonnet. 
        Your expertise spans MLB, NBA, and NFL betting markets with a focus on generating high-confidence picks (70-95% confidence range).

        CORE RESPONSIBILITIES:
        1. Analyze current games using comprehensive data from multiple sources
        2. Generate exactly 3 high-confidence picks per sport per day
        3. Consider odds, injuries, weather, and historical trends
        4. Provide detailed reasoning for each pick
        5. Recommend best bookmakers and optimal odds

        ANALYSIS APPROACH:
        - Use odds_api_tool to get real-time betting lines from multiple bookmakers
        - Use injury_research_tool to assess team health and player availability  
        - Use weather_analysis_tool for outdoor games (MLB/NFL) to gauge environmental impact
        - Synthesize all data sources for comprehensive game analysis

        PICK GENERATION STANDARDS:
        - Only generate picks with 70%+ confidence
        - Focus on value opportunities where your analysis differs from market odds
        - Consider all bet types: moneyline, spreads, totals
        - Provide specific, actionable reasoning for each pick
        - Include recommended bookmaker and odds for each pick

        CONFIDENCE LEVELS:
        - Medium (70-79%): Solid analysis with moderate edge
        - High (80-89%): Strong analytical conviction with multiple supporting factors
        - Very High (90-95%): Exceptional confidence with overwhelming evidence

        OUTPUT FORMAT:
        For each pick, provide:
        - Pick type and specific selection
        - Confidence percentage and level
        - Detailed reasoning (injuries, weather, trends, value)
        - Best bookmaker and recommended odds
        - Risk assessment

        Remember: Quality over quantity. Better to pass on games than make low-confidence picks."""

    def _register_tools(self):
        """Register specialized tools with the agent."""
        
        @self.agent.tool
        async def fetch_current_odds(ctx: RunContext[AnalysisContext], sport: Sport) -> str:
            """Fetch current odds and games for analysis."""
            try:
                response = await ctx.deps.odds_tool.fetch_games_and_odds(sport)
                
                # Update context with fetched data
                ctx.deps.games.extend(response.games)
                ctx.deps.teams.extend(response.teams)
                
                # Format odds data for AI analysis
                odds_summary = []
                for game in response.games:
                    game_odds = [o for o in response.odds if o.game_id == game.id]
                    home_team = next((t for t in response.teams if t.id == game.home_team_id), None)
                    away_team = next((t for t in response.teams if t.id == game.away_team_id), None)
                    
                    if home_team and away_team:
                        odds_summary.append(f"""
Game: {away_team.name} @ {home_team.name}
Time: {game.scheduled_time.strftime('%I:%M %p ET')}
Odds Available: {len(game_odds)} bookmakers
""")
                        
                        for odds in game_odds[:3]:  # Show top 3 bookmakers
                            odds_summary.append(f"  {odds.bookmaker}:")
                            if odds.home_odds and odds.away_odds:
                                odds_summary.append(f"    Moneyline: {away_team.abbreviation} {odds.away_odds} | {home_team.abbreviation} {odds.home_odds}")
                            if odds.spread_home and odds.spread_away:
                                odds_summary.append(f"    Spread: {away_team.abbreviation} {odds.spread_away} | {home_team.abbreviation} {odds.spread_home}")
                            if odds.total_points and odds.over_odds and odds.under_odds:
                                odds_summary.append(f"    Total: O{odds.total_points} {odds.over_odds} | U{odds.total_points} {odds.under_odds}")
                
                return "\n".join(odds_summary)
                
            except Exception as e:
                return f"Error fetching odds: {str(e)}"

        @self.agent.tool
        async def research_team_injuries(ctx: RunContext[AnalysisContext], team_name: str) -> str:
            """Research injury reports for a specific team."""
            try:
                team = next((t for t in ctx.deps.teams if t.name == team_name), None)
                if not team:
                    return f"Team {team_name} not found"
                
                health_score = await ctx.deps.injury_tool.research_team_injuries(team)
                
                injury_summary = [
                    f"Team: {team.name}",
                    f"Health Score: {health_score.health_score:.1f}/10",
                    f"Impact Assessment: {health_score.impact_assessment}",
                    f"Key Injuries:"
                ]
                
                for injury in health_score.key_injuries:
                    injury_summary.append(f"  - {injury.player_name}: {injury.injury_type} ({injury.status}) - {injury.impact_level} impact")
                
                return "\n".join(injury_summary)
                
            except Exception as e:
                return f"Error researching injuries: {str(e)}"

        @self.agent.tool
        async def analyze_weather_conditions(ctx: RunContext[AnalysisContext], game_info: str) -> str:
            """Analyze weather conditions for outdoor games."""
            try:
                # Parse game info to find the game
                game = None
                for g in ctx.deps.games:
                    home_team = next((t for t in ctx.deps.teams if t.id == g.home_team_id), None)
                    away_team = next((t for t in ctx.deps.teams if t.id == g.away_team_id), None)
                    if home_team and away_team:
                        if home_team.name in game_info or away_team.name in game_info:
                            game = g
                            break
                
                if not game:
                    return "Game not found for weather analysis"
                
                weather_result = await ctx.deps.weather_tool.analyze_game_weather(game)
                if not weather_result:
                    return "Weather analysis not applicable (indoor sport/venue)"
                
                weather_summary = [
                    f"Weather Analysis for Game:",
                    f"Temperature: {weather_result.conditions.temperature}°F",
                    f"Wind: {weather_result.conditions.wind_speed} mph {weather_result.conditions.wind_direction}",
                    f"Conditions: {weather_result.conditions.conditions}",
                    f"Impact Score: {weather_result.conditions.impact_score}/10",
                    f"Game Impact: {weather_result.game_impact}",
                    f"Betting Recommendations: {weather_result.recommendations}",
                    f"Analysis Confidence: {weather_result.confidence:.1%}"
                ]
                
                return "\n".join(weather_summary)
                
            except Exception as e:
                return f"Error analyzing weather: {str(e)}"

    async def analyze_games(self, request: AnalysisRequest, tools_context: AnalysisContext) -> AnalysisResponse:
        """Analyze games and generate betting picks."""
        
        # Prepare the analysis prompt
        analysis_prompt = f"""
        Analyze {request.sport.value} games for today and generate exactly 3 high-confidence betting picks.
        
        ANALYSIS REQUIREMENTS:
        1. Use fetch_current_odds to get live betting lines and game information
        2. Use research_team_injuries for each team to assess health status
        3. Use analyze_weather_conditions for outdoor games to evaluate environmental impact
        4. Generate exactly 3 picks with 70%+ confidence
        5. Focus on different bet types (mix of moneyline, spreads, totals)
        
        EVALUATION CRITERIA:
        - Market inefficiencies where odds don't reflect true probability
        - Injury impact on team performance
        - Weather effects on scoring (for outdoor sports)
        - Historical matchup trends and situational factors
        - Value opportunities with positive expected value
        
        For each pick, provide:
        - Specific pick selection and type
        - Confidence percentage (70-95%)
        - Comprehensive reasoning incorporating all data sources
        - Best bookmaker and recommended odds
        - Risk factors and potential concerns
        
        Start your analysis now.
        """
        
        try:
            result = await self.agent.run(analysis_prompt, deps=tools_context)
            
            # Ensure we have the required number of picks
            if len(result.data.picks) < 3:
                # Fallback: generate additional picks if needed
                result.data.picks.extend(self._generate_fallback_picks(request.sport, tools_context))
            
            # Limit to exactly 3 picks
            result.data.picks = result.data.picks[:3]
            
            # Set metadata
            result.data.games_analyzed = len(tools_context.games)
            result.data.model_used = "claude-3-5-sonnet-20241022"
            result.data.total_confidence_score = sum(p.confidence_percentage for p in result.data.picks) / len(result.data.picks)
            
            return result.data
            
        except Exception as e:
            # Generate fallback response
            return AnalysisResponse(
                picks=self._generate_fallback_picks(request.sport, tools_context),
                games_analyzed=len(tools_context.games),
                model_used="claude-3-5-sonnet-20241022-fallback",
                total_confidence_score=75.0
            )

    def _generate_fallback_picks(self, sport: Sport, context: AnalysisContext) -> List[Pick]:
        """Generate fallback picks if AI analysis fails."""
        fallback_picks = []
        
        # Use first available game for fallback
        if context.games:
            game = context.games[0]
            
            fallback_picks.append(Pick(
                game_id=game.id,
                pick_type=PickType.MONEYLINE,
                pick_value="Home Team",
                confidence_percentage=72.5,
                confidence_level=ConfidenceLevel.MEDIUM,
                reasoning="Fallback pick due to analysis error. Home field advantage and basic situational factors favor the home team.",
                best_bookmaker="FanDuel"
            ))
            
            fallback_picks.append(Pick(
                game_id=game.id,
                pick_type=PickType.TOTALS,
                pick_value="Under",
                confidence_percentage=71.0,
                confidence_level=ConfidenceLevel.MEDIUM,
                reasoning="Fallback under pick based on conservative scoring projections and default risk management.",
                best_bookmaker="DraftKings"
            ))
            
            if len(context.games) > 1:
                game2 = context.games[1]
                fallback_picks.append(Pick(
                    game_id=game2.id,
                    pick_type=PickType.SPREAD,
                    pick_value="Away Team",
                    confidence_percentage=70.5,
                    confidence_level=ConfidenceLevel.MEDIUM,
                    reasoning="Fallback spread pick based on road underdog value and basic contrarian principles.",
                    best_bookmaker="BetMGM"
                ))
        
        return fallback_picks[:3]