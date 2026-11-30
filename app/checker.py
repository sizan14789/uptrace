import asyncio
import logging

import httpx

from app import db, mailer

log = logging.getLogger(__name__)


async def check_site(url: str, timeout_ms: int) -> dict:
    try:
        # creates and auto closes client, like file opening and closing in python
        async with httpx.AsyncClient() as client:
            res = await client.get(url, timeout=timeout_ms / 1000)
            return {
                "up": res.status_code < 400,
                "status_code": res.status_code,
                "error": None,
            }
    except Exception as e:  # noqa: BLE001
        return {"up": False, "status_code": None, "error": str(e)}


# holds time and status of every site's last check
last_check = {}


# reusable function for recording the status of a site
async def record_site(m, now):
    response = await check_site(m["url"], m["timeout"])

    # standard logs
    if response["up"]:
        log.info("%s UP", m["name"])
    else:
        log.info(
            "%s DOWN (%s)", m["name"], response["error"] or response["status_code"]
        )

    # alert if no prev record and down or previous check was UP, current is DOWN
    if not response["up"] and (
        m["id"] not in last_check or last_check[m["id"]]["status"]
    ):
        try:
            # run send_mail in a different thread to avoid freezing the event loop
            await asyncio.to_thread(
                mailer.send_mail,
                f"{m['name']} is DOWN",  # subject
                f"Monitor {m['name']} ({m['url']}) is down.\nError: {response['error']}",  # body
            )
        except Exception:
            # mail failure log
            log.exception("mail failed for monitor %s", m["id"])

    # update last check
    last_check[m["id"]] = {"time": now, "status": response["up"]}

    # log to database
    await db.pool.execute(
        "INSERT INTO monitoring_results (monitor_id, status, status_code, error) VALUES ($1, $2, $3, $4)",
        m["id"],
        "UP" if response["up"] else "DOWN",
        response["status_code"],
        response["error"],
    )


async def startup_handler():
    rows = await db.pool.fetch(
        "SELECT DISTINCT ON (monitor_id) monitor_id, status FROM monitoring_results ORDER BY monitor_id, checked_at DESC"
    )
    for m in rows:
        last_check[m["monitor_id"]] = {
            "time": -1000000000,
            "status": m["status"] == "UP",
        }
