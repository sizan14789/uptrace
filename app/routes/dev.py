from fastapi import APIRouter

from app import db
from app.checker import check_site

router = APIRouter(prefix="", tags=["dev"])


@router.get("/health", status_code=200)
async def health():
    return {"status": "ok"}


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
