from typing import Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from backend.config import get_settings
from backend.repositories.user_repo import UserRepo


class OAuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepo(db)
        self.settings = get_settings()

    async def is_connected(self, user_id: str, provider: str = "gmail") -> bool:
        return (await self.repo.get_oauth_token(user_id, provider)) is not None

    async def exchange_and_save_gmail(
        self, user_id: str, server_auth_code: str
    ) -> None:
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": server_auth_code,
                    "client_id": self.settings.google_web_client_id,
                    "client_secret": self.settings.google_web_client_secret.get_secret_value(),
                    "redirect_uri": "",
                    "grant_type": "authorization_code",
                },
            )
            res.raise_for_status()
            payload = res.json()

        refresh_token = payload.get("refresh_token")
        if not refresh_token:
            raise ValueError("No refresh_token returned. Ensure forceCodeForRefreshToken is true.")

        await self.repo.upsert_oauth_token(
            user_id=user_id,
            provider="gmail",
            refresh_token=refresh_token,
            scopes=payload.get("scope", ""),
        )

    async def revoke_gmail(self, user_id: str) -> None:
        refresh_token = await self.repo.delete_oauth_token(user_id, "gmail")
        if refresh_token:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    "https://oauth2.googleapis.com/revoke",
                    params={"token": refresh_token},
                )

    async def get_gmail_access_token(self, user_id: str) -> Optional[str]:
        token_row = await self.repo.get_oauth_token(user_id, "gmail")
        if not token_row:
            return None

        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.settings.google_web_client_id,
                    "client_secret": self.settings.google_web_client_secret.get_secret_value(),
                    "refresh_token": token_row.refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            if res.status_code != 200:
                return None
            return res.json().get("access_token")