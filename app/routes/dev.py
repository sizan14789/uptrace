from os import stat
import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException

from app import db, mailer
from app.auth import verify_session
from app.checker import check_site, record_site

log = logging.getLogger(__name__)


router = APIRouter(prefix="", tags=["dev"], dependencies=[Depends(verify_session)])


# for checking every site manually, no saving
@router.get("/check")
async def check_every_active_site():
    monitors = await db.pool.fetch("SELECT * FROM monitors WHERE status = 'ACTIVE'")
    results = []

    for m in monitors:
        response = await check_site(m["url"], m["timeout"])
        results.append(
            {"id": m["id"], "name": m["name"], "up": "UP" if response["up"] else "DOWN"}
        )

    return results


@router.get("/record")
async def record_without_interval():
    monitors = await db.pool.fetch("SELECT * FROM monitors WHERE status = 'ACTIVE'")
    now = asyncio.get_event_loop().time()

    for m in monitors:
        await record_site(m, now)

    return {"checked": len(monitors)}


@router.get("/mail")
async def demo_mail():
    try:
        await asyncio.to_thread(
            mailer.send_mail,
            "Demo Message",  # subject
            "For demo purposes",  # body
        )
        return { "mail_sending": "done" }
    except Exception:
        log.exception("mail failed for demo use")
        raise HTTPException(status_code=500, detail="Mail seding failed")
