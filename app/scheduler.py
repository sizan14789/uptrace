import asyncio
import logging

from app import checker, db

log = logging.getLogger(__name__)


async def tick():
    now = asyncio.get_event_loop().time()  # time since loop started
    monitors = await db.pool.fetch("SELECT * FROM monitors WHERE status = 'ACTIVE'")

    for m in monitors:
        # skip if interval not over
        if (
            m["id"] in checker.last_check
            and now - checker.last_check[m["id"]]["time"] < m["interval"]
        ):
            continue

        await checker.record_site(m, now)


async def engine():
    while True:
        try:
            await tick()
        except Exception:
            log.exception("tick failed")
        await asyncio.sleep(60)
