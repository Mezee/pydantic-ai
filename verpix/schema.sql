-- VerPicks AI SDK Database Schema

-- Create games table to track game status and results
CREATE TABLE IF NOT EXISTS games (
    id SERIAL PRIMARY KEY,
    game_id VARCHAR(255) UNIQUE NOT NULL,
    sport VARCHAR(20) NOT NULL,
    home_team VARCHAR(100) NOT NULL,
    away_team VARCHAR(100) NOT NULL,
    commence_time TIMESTAMP NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled', -- scheduled, in_progress, completed
    home_score INTEGER,
    away_score INTEGER,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create picks table (if it doesn't exist)
CREATE TABLE IF NOT EXISTS picks (
    id SERIAL PRIMARY KEY,
    game_id VARCHAR(255) NOT NULL,
    sport VARCHAR(20) NOT NULL,
    pick_type VARCHAR(20) NOT NULL, -- h2h, spreads, totals
    pick_description TEXT NOT NULL,
    confidence_score INTEGER NOT NULL,
    best_bookmaker VARCHAR(50) NOT NULL,
    odds VARCHAR(20) NOT NULL,
    reasoning TEXT,
    result VARCHAR(10), -- win, loss, push, null
    actual_score VARCHAR(50), -- e.g., "Yankees: 5 - Red Sox: 3"
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Add indexes for performance
CREATE INDEX IF NOT EXISTS idx_games_status ON games(status);
CREATE INDEX IF NOT EXISTS idx_games_commence_time ON games(commence_time);
CREATE INDEX IF NOT EXISTS idx_games_game_id ON games(game_id);
CREATE INDEX IF NOT EXISTS idx_picks_game_id ON picks(game_id);
CREATE INDEX IF NOT EXISTS idx_picks_sport ON picks(sport);
CREATE INDEX IF NOT EXISTS idx_picks_result ON picks(result);
CREATE INDEX IF NOT EXISTS idx_picks_created_at ON picks(created_at);

-- Add foreign key constraint (optional)
-- ALTER TABLE picks ADD CONSTRAINT fk_picks_game_id FOREIGN KEY (game_id) REFERENCES games(game_id);

-- Remove profit_loss column if it exists (migration)
ALTER TABLE picks DROP COLUMN IF EXISTS profit_loss;

-- Insert some sample data for testing (optional)
INSERT INTO games (game_id, sport, home_team, away_team, commence_time, status) VALUES
('SEA_OAK_2025-07-30T19:10:00Z', 'MLB', 'Oakland Athletics', 'Seattle Mariners', '2025-07-30 19:10:00', 'scheduled'),
('NYY_BOS_2025-07-30T20:10:00Z', 'MLB', 'Boston Red Sox', 'New York Yankees', '2025-07-30 20:10:00', 'scheduled'),
('LAD_SF_2025-07-30T21:45:00Z', 'MLB', 'San Francisco Giants', 'Los Angeles Dodgers', '2025-07-30 21:45:00', 'scheduled')
ON CONFLICT (game_id) DO NOTHING;

-- Sample picks (optional)
INSERT INTO picks (game_id, sport, pick_type, pick_description, confidence_score, best_bookmaker, odds, reasoning) VALUES
('SEA_OAK_2025-07-30T19:10:00Z', 'MLB', 'spreads', 'Seattle Mariners -1.5', 85, 'FanDuel', '+110', 'Mariners have been hot lately and Oakland is struggling'),
('NYY_BOS_2025-07-30T20:10:00Z', 'MLB', 'h2h', 'New York Yankees ML', 78, 'DraftKings', '-165', 'Yankees have the pitching advantage'),
('LAD_SF_2025-07-30T21:45:00Z', 'MLB', 'totals', 'Over 8.5', 72, 'BetMGM', '-110', 'Both teams have been hitting well recently')
ON CONFLICT DO NOTHING;