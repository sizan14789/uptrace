import asyncio
import logging

from fastapi import APIRouter, HTTPException

from app import db
from app.checker import check_site, record_site

log = logging.getLogger(__name__)


router = APIRouter(prefix="", tags=["dev"])


@router.get("/health", status_code=200)
async def health():
    try:
        await db.pool.fetchval("SELECT 1")
        return {"status": "ok", "db": "ok"}
    except Exception:
        log.exception("health check failed")
        raise HTTPException(status_code=503, details="database unreachable")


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
