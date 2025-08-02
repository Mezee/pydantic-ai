import asyncio
import os
import asyncpg
from datetime import datetime
from dotenv import load_dotenv

async def apply_schema():
    load_dotenv()
    database_url = os.getenv('DATABASE_URL', 'postgresql://localhost/verpix_test')
    
    # Remove any driver specifications
    clean_url = database_url.replace('+asyncpg', '').replace('postgresql://', 'postgresql://')
    
    conn = await asyncpg.connect(clean_url)
    
    # Create tables first
    await conn.execute('''
        CREATE TABLE IF NOT EXISTS games (
            id SERIAL PRIMARY KEY,
            game_id VARCHAR(255) UNIQUE NOT NULL,
            sport VARCHAR(20) NOT NULL,
            home_team VARCHAR(100) NOT NULL,
            away_team VARCHAR(100) NOT NULL,
            commence_time TIMESTAMP NOT NULL,
            status VARCHAR(20) DEFAULT 'scheduled',
            home_score INTEGER,
            away_score INTEGER,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    print('Created games table')
    
    await conn.execute('''
        CREATE TABLE IF NOT EXISTS picks (
            id SERIAL PRIMARY KEY,
            game_id VARCHAR(255) NOT NULL,
            sport VARCHAR(20) NOT NULL,
            pick_type VARCHAR(20) NOT NULL,
            pick_description TEXT NOT NULL,
            confidence_score INTEGER NOT NULL,
            best_bookmaker VARCHAR(50) NOT NULL,
            odds VARCHAR(20) NOT NULL,
            reasoning TEXT,
            result VARCHAR(10),
            actual_score VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP
        )
    ''')
    print('Created picks table')
    
    # Create indexes
    indexes = [
        'CREATE INDEX IF NOT EXISTS idx_games_status ON games(status)',
        'CREATE INDEX IF NOT EXISTS idx_games_commence_time ON games(commence_time)',
        'CREATE INDEX IF NOT EXISTS idx_games_game_id ON games(game_id)',
        'CREATE INDEX IF NOT EXISTS idx_picks_game_id ON picks(game_id)',
        'CREATE INDEX IF NOT EXISTS idx_picks_sport ON picks(sport)',
        'CREATE INDEX IF NOT EXISTS idx_picks_result ON picks(result)',
        'CREATE INDEX IF NOT EXISTS idx_picks_created_at ON picks(created_at)'
    ]
    
    for index_sql in indexes:
        await conn.execute(index_sql)
        print(f'Created index: {index_sql.split()[-1]}')
    
    # Insert sample data
    await conn.execute('''
        INSERT INTO games (game_id, sport, home_team, away_team, commence_time, status) VALUES
        ($1, $2, $3, $4, $5, $6),
        ($7, $8, $9, $10, $11, $12),
        ($13, $14, $15, $16, $17, $18)
        ON CONFLICT (game_id) DO NOTHING
    ''', 
    'SEA_OAK_2025-07-30T19:10:00Z', 'MLB', 'Oakland Athletics', 'Seattle Mariners', datetime(2025, 7, 30, 19, 10, 0), 'scheduled',
    'NYY_BOS_2025-07-30T20:10:00Z', 'MLB', 'Boston Red Sox', 'New York Yankees', datetime(2025, 7, 30, 20, 10, 0), 'scheduled',
    'LAD_SF_2025-07-30T21:45:00Z', 'MLB', 'San Francisco Giants', 'Los Angeles Dodgers', datetime(2025, 7, 30, 21, 45, 0), 'scheduled'
    )
    print('Inserted sample games')
    
    await conn.execute('''
        INSERT INTO picks (game_id, sport, pick_type, pick_description, confidence_score, best_bookmaker, odds, reasoning) VALUES
        ($1, $2, $3, $4, $5, $6, $7, $8),
        ($9, $10, $11, $12, $13, $14, $15, $16),
        ($17, $18, $19, $20, $21, $22, $23, $24)
        ON CONFLICT DO NOTHING
    ''',
    'SEA_OAK_2025-07-30T19:10:00Z', 'MLB', 'spreads', 'Seattle Mariners -1.5', 85, 'FanDuel', '+110', 'Mariners have been hot lately and Oakland is struggling',
    'NYY_BOS_2025-07-30T20:10:00Z', 'MLB', 'h2h', 'New York Yankees ML', 78, 'DraftKings', '-165', 'Yankees have the pitching advantage',
    'LAD_SF_2025-07-30T21:45:00Z', 'MLB', 'totals', 'Over 8.5', 72, 'BetMGM', '-110', 'Both teams have been hitting well recently'
    )
    print('Inserted sample picks')
    
    await conn.close()
    print('Schema applied successfully!')

if __name__ == "__main__":
    asyncio.run(apply_schema())