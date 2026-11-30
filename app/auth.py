from fastapi import Cookie, HTTPException

from app import db


async def verify_session(session: str | None = Cookie(default=None)):
    # FastAPI reads the "session" cookie from the request.
    if session is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    row = await db.pool.fetchrow(
        "SELECT id FROM sessions WHERE id = $1 AND expires_at > NOW()",
        session,
    )

    # No row = token doesn't exist or already expired.
    if row is None:
        # delete the dead row so the table doesn't grow forever.
        await db.pool.execute("DELETE FROM sessions WHERE id = $1", session)
        raise HTTPException(status_code=401, detail="Session invalid or expired")
