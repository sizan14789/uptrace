import secrets

from fastapi import APIRouter, Depends, HTTPException, Response

from app import db
from app.auth import verify_session
from app.config import settings
from app.models import LoginCredentials

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", dependencies=[Depends(verify_session)])
async def me():
    return {"authenticated": True}


@router.post("/login")
async def login(body: LoginCredentials, response: Response):
    if body.password != settings.auth_password:
        raise HTTPException(status_code=401, detail="Invalid password")

    token = secrets.token_urlsafe(32)
    await db.pool.execute(
        "INSERT INTO sessions (id, expires_at) VALUES ($1, NOW() + INTERVAL '7 days')",
        token,
    )

    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=settings.env == "PROD",
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )
    return {"authenticated": True}
