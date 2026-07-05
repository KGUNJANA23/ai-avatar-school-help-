import os
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker

async def check_users_table():
    database_url = os.getenv('DATABASE_URL')
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        result = await conn.execute("SELECT * FROM information_schema.tables WHERE table_name='users'")
        exists = result.scalar() is not None
        print(f'Users table exists: {exists}')

if __name__ == '__main__':
    asyncio.run(check_users_table())
