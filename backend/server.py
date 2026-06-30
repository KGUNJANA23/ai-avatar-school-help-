from fastapi import FastAPI, APIRouter, Depends, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import select, String, DateTime
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from passlib.context import CryptContext
from typing import List
import uuid
from datetime import datetime, timezone

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Database configuration
DATABASE_URL = os.environ.get('DATABASE_URL', '')

# If DATABASE_URL starts with postgresql://, replace it with postgresql+asyncpg:// for async compatibility
if DATABASE_URL.startswith('postgresql://'):
    DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://', 1)

# Only configure engine if DATABASE_URL is set
engine = None
SessionLocal = None
if DATABASE_URL and not DATABASE_URL.startswith('your-supabase-connection-string-here'):
    try:
        engine = create_async_engine(
            DATABASE_URL, 
            echo=True,
            connect_args={"prepared_statement_cache_size": 0}
        )
        SessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=AsyncSession)
    except Exception as e:
        print(f"Error creating database engine: {e}")

Base = declarative_base()

# SQLAlchemy ORM Models
class Profile(Base):
    __tablename__ = "profiles"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    client_name: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class ChatMessage(Base):
    __tablename__ = "chat_history"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String, nullable=False)
    sender: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

# DB Dependency helper
async def get_db():
    if SessionLocal is None:
        raise HTTPException(status_code=500, detail="Database connection not configured. Please check your DATABASE_URL in .env.")
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

# Pydantic schemas
class StatusCheck(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    client_name: str
    created_at: datetime

class StatusCheckCreate(BaseModel):
    client_name: str

class ChatMessageCreate(BaseModel):
    session_id: str
    sender: str
    message: str

class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    session_id: str
    sender: str
    message: str
    created_at: datetime

class UserSignUp(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str

class UserSignIn(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    email: str
    name: str
    created_at: datetime

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Hello World"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate, db: AsyncSession = Depends(get_db)):
    profile = Profile(client_name=input.client_name)
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Profile).order_by(Profile.created_at.desc()))
    return result.scalars().all()

# Chat History Endpoints
@api_router.post("/chat/messages", response_model=ChatMessageResponse)
async def save_chat_message(input: ChatMessageCreate, db: AsyncSession = Depends(get_db)):
    msg = ChatMessage(session_id=input.session_id, sender=input.sender, message=input.message)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg

@api_router.get("/chat/messages/{session_id}", response_model=List[ChatMessageResponse])
async def get_chat_history(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()))
    return result.scalars().all()

# Authentication Endpoints
@api_router.post("/auth/signup", response_model=UserResponse)
async def signup(input: UserSignUp, db: AsyncSession = Depends(get_db)):
    # Check if user already exists
    stmt = select(User).filter(User.email == input.email.lower())
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password and create user
    hashed = hash_password(input.password)
    new_user = User(email=input.email.lower(), password_hash=hashed, name=input.name)
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@api_router.post("/auth/signin", response_model=UserResponse)
async def signin(input: UserSignIn, db: AsyncSession = Depends(get_db)):
    # Look up user
    stmt = select(User).filter(User.email == input.email.lower())
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not verify_password(input.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    return user

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Startup and shutdown hooks
@app.on_event("startup")
async def startup_db():
    if engine:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown_db_client():
    if engine:
        await engine.dispose()