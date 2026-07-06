import os
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
import dotenv

dotenv.load_dotenv()

async def test_connection():
    database_url = os.getenv('DATABASE_URL')
    engine = create_async_engine(
        database_url,
        connect_args={
            "prepared_statement_cache_size": 0,
            "statement_cache_size": 0,
        }
    )
    async with engine.begin() as conn:
        from sqlalchemy import text
        result = await conn.execute(text("SELECT 1"))
        users = result.fetchall()
        print("DATABASE CONNECTIVITY SUCCESS:", users)

if __name__ == '__main__':
    asyncio.run(test_connection())
