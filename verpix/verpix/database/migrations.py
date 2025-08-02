"""Database migration utilities for Verpix."""

import asyncio
from datetime import datetime
from typing import Optional

import asyncpg
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from .models import Base


async def create_database(database_url: str, drop_if_exists: bool = False) -> bool:
    """Create database and all tables."""
    try:
        # Parse database URL to get connection info
        if "postgresql://" in database_url:
            # Convert to asyncpg format
            db_url = database_url.replace("postgresql://", "").replace("asyncpg://", "")
            
            # Extract database name
            if "@" in db_url and "/" in db_url:
                conn_part, db_name = db_url.rsplit("/", 1)
                db_name = db_name.split("?")[0]  # Remove query parameters
            else:
                raise ValueError("Invalid database URL format")
            
            # Connect to postgres database to create our database
            postgres_url = f"postgresql://{conn_part}/postgres"
            
            # Create database if it doesn't exist
            conn = await asyncpg.connect(postgres_url)
            
            if drop_if_exists:
                await conn.execute(f'DROP DATABASE IF EXISTS "{db_name}"')
            
            # Check if database exists
            exists = await conn.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", db_name
            )
            
            if not exists:
                await conn.execute(f'CREATE DATABASE "{db_name}"')
                print(f"✅ Created database: {db_name}")
            else:
                print(f"ℹ️  Database already exists: {db_name}")
            
            await conn.close()
        
        # Create tables using SQLAlchemy
        engine = create_engine(database_url.replace("+asyncpg", ""))
        
        # Create all tables
        Base.metadata.create_all(engine)
        print("✅ Created all database tables")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False


async def run_migrations(database_url: str) -> bool:
    """Run database migrations."""
    try:
        # For now, just ensure tables exist
        # In production, you'd use Alembic for proper migrations
        return await create_database(database_url, drop_if_exists=False)
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False


async def seed_test_data(database_url: str) -> bool:
    """Seed database with test data."""
    try:
        # This would populate the database with sample data for testing
        # For now, just return success
        print("ℹ️  Test data seeding not implemented yet")
        return True
        
    except Exception as e:
        print(f"❌ Failed to seed test data: {e}")
        return False


async def check_database_health(database_url: str) -> dict:
    """Check database connectivity and health."""
    try:
        conn = await asyncpg.connect(database_url)
        
        # Check basic connectivity
        result = await conn.fetchval("SELECT 1")
        
        # Check table existence
        tables = await conn.fetch("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        
        table_names = [row['table_name'] for row in tables]
        expected_tables = ['teams', 'games', 'odds', 'picks', 'injury_reports']
        missing_tables = [t for t in expected_tables if t not in table_names]
        
        await conn.close()
        
        return {
            'connected': True,
            'tables_exist': len(missing_tables) == 0,
            'missing_tables': missing_tables,
            'total_tables': len(table_names),
            'timestamp': datetime.now()
        }
        
    except Exception as e:
        return {
            'connected': False,
            'error': str(e),
            'timestamp': datetime.now()
        }


async def backup_database(database_url: str, backup_path: Optional[str] = None) -> bool:
    """Create database backup."""
    try:
        # This would implement database backup functionality
        # For now, just return success
        print("ℹ️  Database backup not implemented yet")
        return True
        
    except Exception as e:
        print(f"❌ Backup failed: {e}")
        return False


async def restore_database(database_url: str, backup_path: str) -> bool:
    """Restore database from backup."""
    try:
        # This would implement database restore functionality
        # For now, just return success
        print("ℹ️  Database restore not implemented yet")
        return True
        
    except Exception as e:
        print(f"❌ Restore failed: {e}")
        return False


def get_migration_status(database_url: str) -> dict:
    """Get current migration status."""
    # This would check which migrations have been applied
    # For now, return basic status
    return {
        'current_version': '1.0.0',
        'pending_migrations': [],
        'last_migration': datetime.now()
    }


if __name__ == "__main__":
    # CLI for running migrations
    import os
    import sys
    from dotenv import load_dotenv
    
    load_dotenv()
    
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL not found in environment variables")
        sys.exit(1)
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "create":
            success = asyncio.run(create_database(database_url))
        elif command == "migrate":
            success = asyncio.run(run_migrations(database_url))
        elif command == "seed":
            success = asyncio.run(seed_test_data(database_url))
        elif command == "health":
            health = asyncio.run(check_database_health(database_url))
            print(f"Database health: {health}")
            success = health['connected']
        elif command == "backup":
            success = asyncio.run(backup_database(database_url))
        else:
            print(f"Unknown command: {command}")
            print("Available commands: create, migrate, seed, health, backup")
            sys.exit(1)
        
        sys.exit(0 if success else 1)
    else:
        print("Usage: python migrations.py <command>")
        print("Commands: create, migrate, seed, health, backup")
        sys.exit(1)