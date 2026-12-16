from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.user import Device, OAuthToken, User


class UserRepo:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def upsert_device(
        self, user_id: str, device_id: str, device_name: str, fcm_token: str
    ) -> Device:
        stmt = select(Device).where(
            Device.user_id == user_id, Device.device_id == device_id
        )
        device = (await self.db.execute(stmt)).scalar_one_or_none()
        if device:
            device.device_name = device_name
            device.fcm_token = fcm_token
            device.updated_at = datetime.now(timezone.utc)
        else:
            device = Device(
                user_id=user_id,
                device_id=device_id,
                device_name=device_name,
                fcm_token=fcm_token,
            )
            self.db.add(device)
        await self.db.commit()
        await self.db.refresh(device)
        return device

    async def remove_device(self, user_id: str, device_id: str) -> None:
        await self.db.execute(
            delete(Device).where(
                Device.user_id == user_id, Device.device_id == device_id
            )
        )
        await self.db.commit()

    async def get_target_device(
        self, user_id: str, device_id: Optional[str] = None
    ) -> Optional[Device]:
        stmt = select(Device).where(Device.user_id == user_id)
        if device_id:
            stmt = stmt.where(Device.device_id == device_id)
        else:
            stmt = stmt.order_by(Device.updated_at.desc())
        return (await self.db.execute(stmt)).scalars().first()

    async def upsert_oauth_token(
        self, user_id: str, provider: str, refresh_token: str, scopes: str = ""
    ) -> OAuthToken:
        stmt = select(OAuthToken).where(
            OAuthToken.user_id == user_id, OAuthToken.provider == provider
        )
        token = (await self.db.execute(stmt)).scalar_one_or_none()
        if token:
            token.refresh_token = refresh_token
            token.scopes = scopes
            token.updated_at = datetime.now(timezone.utc)
        else:
            token = OAuthToken(
                user_id=user_id,
                provider=provider,
                refresh_token=refresh_token,
                scopes=scopes,
            )
            self.db.add(token)
        await self.db.commit()
        await self.db.refresh(token)
        return token

    async def get_oauth_token(
        self, user_id: str, provider: str
    ) -> Optional[OAuthToken]:
        stmt = select(OAuthToken).where(
            OAuthToken.user_id == user_id, OAuthToken.provider == provider
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def delete_oauth_token(self, user_id: str, provider: str) -> Optional[str]:
        token = await self.get_oauth_token(user_id, provider)
        if not token:
            return None
        refresh_token = token.refresh_token
        await self.db.delete(token)
        await self.db.commit()
        return refresh_token

    async def set_gemini_api_key(self, user_id: str, api_key: str) -> None:
        user = await self.db.get(User, user_id)
        if user:
            user.gemini_api_key = api_key.strip()
            user.onboarding_completed = True
            await self.db.commit()

    async def get_gemini_api_key(self, user_id: str) -> Optional[str]:
        user = await self.db.get(User, user_id)
        return user.gemini_api_key if user else None