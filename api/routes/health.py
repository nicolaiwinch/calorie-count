"""
Apple Health sync routes.

An iOS Shortcut (or Health Auto Export) POSTs the day's resting and active
energy here on a schedule. The frontend's manual display mode reads these
values instead of the manually-entered resting calories / exercise entries.

Auth: the POST must carry the user's PIN in the `X-Pin` header, so only the
owner's device can push data. A user without a PIN cannot sync.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from config import STORAGE

router = APIRouter(prefix="/api/health", tags=["health"])


class HealthIn(BaseModel):
    date: str          # YYYY-MM-DD (the device's local day)
    resting: float     # resting / basal energy for the day (kcal) — rounded on save
    active: float      # active energy for the day (kcal) — rounded on save


@router.get("/{user_id}/{day}")
def get_health(user_id: str, day: str) -> dict:
    """Return the stored sample for a day, or an empty object if none."""
    return STORAGE.get_health(user_id, day) or {}


@router.post("/{user_id}")
def save_health(user_id: str, sample: HealthIn, x_pin: str | None = Header(default=None)) -> dict:
    user = STORAGE.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    pin = user.get("pin", "")
    if not pin or x_pin != pin:
        raise HTTPException(status_code=401, detail="Invalid or missing PIN")

    data = sample.model_dump()
    data["resting"] = round(data["resting"])
    data["active"] = round(data["active"])
    data["updated"] = datetime.now(timezone.utc).isoformat()
    return STORAGE.save_health(user_id, sample.date, data)
