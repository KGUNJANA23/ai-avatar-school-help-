import os
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User

async def get_all_users():
    database_url = os.getenv('DATABASE_URL')
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        result = await conn.execute("SELECT * FROM users")
        users = result.fetchall()
        print(users)

if __name__ == '__main__':
    asyncio.run(get_all_users())
