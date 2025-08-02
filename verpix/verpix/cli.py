"""Verpix CLI interface."""

import asyncio
import typer
from typing import Optional

from .core import verpix_system
from .models import Sport

app = typer.Typer(
    name="verpix",
    help="Verpix - Intelligent sports betting analysis system",
    add_completion=False
)


@app.command()
def start():
    """Start the Verpix system with automated scheduling."""
    asyncio.run(verpix_system.start())


@app.command()
def status():
    """Check system status and health."""
    asyncio.run(verpix_system.check_system_status())


@app.command()
def config():
    """Display current system configuration."""
    verpix_system.get_config_summary()


@app.command()
def analyze(
    sport: Optional[str] = typer.Argument(None, help="Sport to analyze (MLB, NBA, NFL)"),
    force: bool = typer.Option(False, "--force", "-f", help="Force analysis even if recent data exists")
):
    """Run manual analysis for specific sport or all sports."""
    sport_enum = None
    if sport:
        try:
            sport_enum = Sport(sport.upper())
        except ValueError:
            typer.echo(f"❌ Invalid sport: {sport}. Valid options: MLB, NBA, NFL")
            raise typer.Exit(1)
    
    asyncio.run(verpix_system.run_manual_analysis(sport_enum, force))


@app.command()
def test_notification():
    """Send a test notification to verify Telegram integration."""
    asyncio.run(verpix_system.send_test_notification())


@app.command()
def init():
    """Initialize the system without starting the scheduler."""
    async def init_only():
        await verpix_system.initialize()
        typer.echo("✅ System initialized successfully")
    
    asyncio.run(init_only())


def main():
    """Main CLI entry point."""
    app()


if __name__ == "__main__":
    main()