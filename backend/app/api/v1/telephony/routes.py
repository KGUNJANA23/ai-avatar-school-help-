from fastapi import APIRouter, Depends, status, HTTPException, Form, Response, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db_session
from app.schemas.common import SchemaBase
from typing import List, Optional
from twilio.twiml.voice_response import VoiceResponse, Gather
from app.ai.provider import get_ai_engine
import json

router = APIRouter(tags=["telephony"])


class TelephonyStatusResponse(SchemaBase):
    connected: bool
    phone_number: str
    sid: str
    carrier: str
    country: str


class TelephonyNode(SchemaBase):
    id: str
    name: str
    ip: str
    port: int
    status: str
    latency: str


class ProvisionRequest(SchemaBase):
    area_code: str
    country_code: str = "US"


class SettingsRequest(SchemaBase):
    inbound_url: str
    outbound_url: str
    recording_enabled: bool


@router.get("/status", response_model=TelephonyStatusResponse)
async def get_status(db: AsyncSession = Depends(get_db_session)):
    return TelephonyStatusResponse(
        connected=True,
        phone_number="+1 (617) 555-8821",
        sid="PN8c7a6e1234bc5678def90abcdef12345",
        carrier="Twilio Voice",
        country="US"
    )


@router.get("/nodes", response_model=List[TelephonyNode])
async def get_nodes(db: AsyncSession = Depends(get_db_session)):
    return [
        TelephonyNode(id="node-us-east", name="US East Trunk (Virginia)", ip="54.172.60.0", port=5060, status="active", latency="42ms"),
        TelephonyNode(id="node-eu-west", name="EU West Trunk (Dublin)", ip="54.244.51.0", port=5060, status="active", latency="118ms"),
        TelephonyNode(id="node-ap-south", name="AP South Trunk (Mumbai)", ip="54.244.52.0", port=5060, status="standby", latency="210ms")
    ]


@router.post("/provision", response_model=TelephonyStatusResponse)
async def provision_number(payload: ProvisionRequest, db: AsyncSession = Depends(get_db_session)):
    return TelephonyStatusResponse(
        connected=True,
        phone_number=f"+1 ({payload.area_code}) 555-0199",
        sid="PN" + "".join([str(status) for status in range(10)]) + "abcdef1234",
        carrier="Twilio Voice",
        country=payload.country_code
    )


@router.put("/settings", status_code=status.HTTP_200_OK)
async def update_settings(payload: SettingsRequest, db: AsyncSession = Depends(get_db_session)):
    return {"message": "Telephony settings updated successfully"}


@router.post("/incoming")
async def handle_incoming_call(
    From: str = Form(...),
    CallSid: str = Form(...)
):
    """Webhook triggered by Twilio when a call is received."""
    response = VoiceResponse()
    
    # Welcome the caller
    response.say("Hello. I am the Aetheric AI Assistant. How can I help you today?", voice="Polly.Joanna-Neural")
    
    # Gather speech input
    gather = Gather(input="speech", action="/api/v1/telephony/process", timeout=3, speechTimeout="auto")
    response.append(gather)
    
    return Response(content=str(response), media_type="application/xml")


@router.post("/process")
async def process_speech(
    CallSid: str = Form(...),
    SpeechResult: str = Form(None)
):
    """Webhook triggered by Twilio Gather after capturing speech."""
    response = VoiceResponse()
    
    if not SpeechResult:
        # If no speech was captured, prompt again
        response.say("I didn't quite catch that. Could you please repeat?", voice="Polly.Joanna-Neural")
        gather = Gather(input="speech", action="/api/v1/telephony/process", timeout=3, speechTimeout="auto")
        response.append(gather)
        return Response(content=str(response), media_type="application/xml")
        
    try:
        # Process the speech with the AI Engine (non-streaming for Twilio TwiML)
        ai_engine = get_ai_engine()
        
        # We collect the full response since basic TwiML <Say> cannot stream chunks directly.
        # (For streaming audio, we would need to use Twilio Media Streams over WebSockets)
        ai_response_text = ""
        async for chunk in ai_engine.stream_response(
            user_id="20260000-0000-4000-8000-000000000000",
            user_message=SpeechResult,
            avatar="aria",
        ):
            ai_response_text += chunk
            
        # Strip Markdown and say the response
        clean_text = ai_response_text.replace("*", "").replace("#", "")
        response.say(clean_text, voice="Polly.Joanna-Neural")
        
    except Exception as e:
        print(f"Telephony process error: {e}")
        response.say("I'm sorry, I'm having trouble connecting right now.", voice="Polly.Joanna-Neural")
        
    # Gather next input to continue conversation
    gather = Gather(input="speech", action="/api/v1/telephony/process", timeout=3, speechTimeout="auto")
    response.append(gather)
    
    return Response(content=str(response), media_type="application/xml")
