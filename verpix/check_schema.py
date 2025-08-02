import asyncio
import asyncpg
import os
from dotenv import load_dotenv

async def check_constraints():
    load_dotenv()
    database_url = os.getenv('DATABASE_URL', 'postgresql://localhost/verpix_test')
    clean_url = database_url.replace('+asyncpg', '')
    
    conn = await asyncpg.connect(clean_url)
    
    # Check for any foreign key constraints
    constraints = await conn.fetch('''
        SELECT conname, contype, pg_get_constraintdef(oid) as definition
        FROM pg_constraint 
        WHERE contype = 'f'
    ''')
    
    print('Foreign key constraints:')
    for constraint in constraints:
        print(f'  - {constraint["conname"]}: {constraint["definition"]}')
    
    # Check table schemas
    tables = await conn.fetch('''
        SELECT table_name, column_name, data_type, is_nullable
        FROM information_schema.columns 
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
    ''')
    
    current_table = None
    for row in tables:
        if current_table != row['table_name']:
            current_table = row['table_name']
            print(f'\nTable: {current_table}')
        print(f'  - {row["column_name"]}: {row["data_type"]} (nullable: {row["is_nullable"]})')
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(check_constraints())