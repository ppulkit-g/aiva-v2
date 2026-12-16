from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import get_current_user
from backend.core.database import get_db
from backend.models.user import User
from backend.services.oauth_service import OAuthService

import httpx
from backend.repositories.user_repo import UserRepo

router = APIRouter(prefix="/auth", tags=["auth"])


class GmailConnectRequest(BaseModel):
    server_auth_code: str


class SaveGeminiKeyRequest(BaseModel):
    api_key: str

@router.get("/me")
async def get_me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "has_gemini_key": bool(user.gemini_api_key),
        "onboarding_completed": user.onboarding_completed,
    }

@router.post("/gemini-key")
async def save_gemini_key(
    payload: SaveGeminiKeyRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = payload.api_key.strip()
    # Lightweight validation against Gemini models list
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            params={"key": key},
        )
        if res.status_code != 200:
            raise HTTPException(status_code=400, detail="Invalid Gemini API key")

    await UserRepo(db).set_gemini_api_key(user.id, key)
    return {"status": "saved", "has_gemini_key": True}


@router.get("/gmail/status")
async def gmail_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connected = await OAuthService(db).is_connected(user.id, "gmail")
    return {"connected": connected}


@router.post("/gmail/connect")
async def gmail_connect(
    payload: GmailConnectRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        await OAuthService(db).exchange_and_save_gmail(user.id, payload.server_auth_code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Gmail connect failed: {exc}")
    return {"connected": True}


@router.post("/gmail/disconnect")
async def gmail_disconnect(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await OAuthService(db).revoke_gmail(user.id)
    return {"connected": False}