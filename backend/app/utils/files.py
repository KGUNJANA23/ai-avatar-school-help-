from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import UploadFile

UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "profile_pictures"


async def save_profile_picture(file: UploadFile, user_id: UUID) -> str:
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "profile-picture").suffix or ".png"
    filename = f"{user_id}{suffix}"
    target_path = UPLOAD_ROOT / filename
    content = await file.read()
    target_path.write_bytes(content)
    return str(target_path.relative_to(UPLOAD_ROOT.parents[1]))
