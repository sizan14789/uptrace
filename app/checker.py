import logging

import httpx

from app import db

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

    # mail if last status was okay, this status wasn't
    if m["id"] in last_check and last_check[m["id"]]["status"] and not response["up"]:
        print("Mail here")
        print(m["id"])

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
