from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db_session
from app.schemas.common import SchemaBase
from typing import List

router = APIRouter(prefix="/integrations", tags=["integrations"])


class IntegrationStatus(SchemaBase):
    name: str
    connected: bool
    description: str


class ConnectRequest(SchemaBase):
    api_key: str
    api_secret: str | None = None


# Keep track of connected integrations in memory for the demo
CONNECTIONS = {
    "groq": True,
    "supabase": True,
    "twilio": False,
    "stripe": False,
    "salesforce": False,
    "gmail": False,
    "deepgram": False,
    "elevenlabs": False
}


@router.get("", response_model=List[IntegrationStatus])
async def get_integrations(db: AsyncSession = Depends(get_db_session)):
    descriptions = {
        "groq": "Llama 3.1 & Whisper LLM completion acceleration.",
        "supabase": "PostgreSQL relational persistence & Auth management.",
        "twilio": "SIP trunks, inbound routing & virtual phone numbers.",
        "stripe": "Secure payment handling for registration & tuition fees.",
        "salesforce": "Synchronize lead funnels and student CRM records.",
        "gmail": "Email outbound notifications & admissions checklists.",
        "deepgram": "Sub-100ms real-time audio streaming speech-to-text.",
        "elevenlabs": "Realistic conversational text-to-speech voice clones."
    }
    return [
        IntegrationStatus(
            name=name,
            connected=connected,
            description=descriptions.get(name, "")
        )
        for name, connected in CONNECTIONS.items()
    ]


@router.post("/{name}/connect", status_code=status.HTTP_200_OK)
async def connect_integration(name: str, payload: ConnectRequest, db: AsyncSession = Depends(get_db_session)):
    name_lower = name.lower()
    if name_lower not in CONNECTIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Integration not found")
    CONNECTIONS[name_lower] = True
    return {"message": f"Successfully connected to {name}"}


@router.delete("/{name}", status_code=status.HTTP_200_OK)
async def disconnect_integration(name: str, db: AsyncSession = Depends(get_db_session)):
    name_lower = name.lower()
    if name_lower not in CONNECTIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Integration not found")
    CONNECTIONS[name_lower] = False
    return {"message": f"Successfully disconnected from {name}"}
