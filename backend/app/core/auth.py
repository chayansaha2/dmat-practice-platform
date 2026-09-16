import os

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.supabase import SUPABASE_URL, SUPABASE_SECRET_KEY


security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """
    Verify the user's JWT through Supabase Auth without touching
    the backend database client's auth session.

    This keeps user JWTs completely separate from the server-side
    Supabase database client.
    """

    token = credentials.credentials

    try:
        response = httpx.get(
            f"{SUPABASE_URL}/auth/v1/user",
            headers={
                "Authorization": f"Bearer {token}",
                "apikey": SUPABASE_SECRET_KEY,
            },
            timeout=10.0,
        )

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token",
            )

        data = response.json()

        user_id = data.get("id")
        email = data.get("email")

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
            )

        return {
            "id": str(user_id),
            "email": email,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(
            "AUTH VERIFICATION ERROR:",
            repr(exc),
            flush=True,
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication service unavailable",
        )
