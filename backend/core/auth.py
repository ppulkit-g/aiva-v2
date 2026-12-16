import os
import firebase_admin
from firebase_admin import auth as firebase_auth, credentials
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings
from backend.core.database import get_db
from backend.models.user import User

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=True)


def init_firebase() -> None:
    if not firebase_admin._apps and os.path.exists(settings.firebase_cred_path):
        cred = credentials.Certificate(settings.firebase_cred_path)
        firebase_admin.initialize_app(cred)


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    init_firebase()
    try:
        decoded = firebase_auth.verify_id_token(creds.credentials)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired Firebase token: {exc}",
        )

    uid = decoded.get("uid")
    email = (decoded.get("email") or "").strip().lower()
    name = decoded.get("name") or (email.split("@")[0] if email else "User")

    if not uid or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing uid or email",
        )

    result = await db.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(id=uid, email=email, name=name)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return user