import os
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User
from app.repositories.user import UserRepository

async def test_email_exists(email):
    database_url = os.getenv('DATABASE_URL')
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        exists = await UserRepository.email_exists(conn, email)
        print(f'Email {email} exists: {exists}')

if __name__ == '__main__':
    email_to_test = 'testuser@example.com'
    asyncio.run(test_email_exists(email_to_test))
