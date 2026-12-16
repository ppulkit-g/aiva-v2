from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import get_current_user
from backend.core.database import get_db
from backend.models.user import User
from backend.repositories.user_repo import UserRepo

router = APIRouter(prefix="/devices", tags=["devices"])


class RegisterDeviceRequest(BaseModel):
    device_id: str
    device_name: str = "Android Device"
    fcm_token: str


class UnregisterDeviceRequest(BaseModel):
    device_id: str


@router.post("/register")
async def register_device(
    payload: RegisterDeviceRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    device = await UserRepo(db).upsert_device(
        user_id=user.id,
        device_id=payload.device_id,
        device_name=payload.device_name,
        fcm_token=payload.fcm_token,
    )
    return {"status": "saved", "device_id": device.device_id, "device_name": device.device_name}


@router.post("/unregister")
async def unregister_device(
    payload: UnregisterDeviceRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await UserRepo(db).remove_device(user.id, payload.device_id)
    return {"status": "unregistered", "device_id": payload.device_id}