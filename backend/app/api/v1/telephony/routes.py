from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db_session
from app.schemas.common import SchemaBase
from typing import List, Optional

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
