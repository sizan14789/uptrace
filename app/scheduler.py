import asyncio

from app import db
from app.checker import check_site

last_checked_at = {}


async def tick():
    now = asyncio.get_event_loop().time()  # time since loop started
    monitors = await db.pool.fetch("SELECT * FROM monitors WHERE status = 'ACTIVE'")

    for m in monitors:
        if (
            m["id"] in last_checked_at
            and now - last_checked_at[m["id"]] < m["interval"]
        ):
            continue

        last_checked_at[m["id"]] = now
        response = await check_site(m["url"], m["timeout"])

        await db.pool.execute(
            "INSERT INTO monitoring_results (monitor_id, status, status_code, error) VALUES ($1, $2, $3, $4)",
            m["id"],
            "UP" if response["up"] else "DOWN",
            response["status_code"],
            response["error"],
        )


async def engine():
    while True:
        try:
            await tick()
        except Exception as e:
            print(f"tick failed: {e}")
        await asyncio.sleep(60)
