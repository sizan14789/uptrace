from fastapi import APIRouter, HTTPException

from app import db
from app.models import MonitorCreate, MonitorUpdate

router = APIRouter(prefix="/monitors", tags=["monitors"])


# monitor list
@router.get("/")
async def get_monitors():
    rows = await db.pool.fetch("SELECT * FROM monitors")
    return [dict(r) for r in rows]


# single monitor info
@router.get("/{monitor_id}")
async def monitor_by_id(monitor_id: int):
    row = await db.pool.fetchrow("SELECT * FROM monitors WHERE id = $1", monitor_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return dict(row)


# all monitor latest status
@router.get("/status")
async def status():
    rows = await db.pool.fetch(
        """SELECT DISTINCT ON (monitor_id) monitor_id, status, status_code, checked_at 
        FROM monitoring_results 
        ORDER BY monitor_id, checked_at DESC"""
    )
    return [dict(r) for r in rows]


# single monitor history
@router.get("/status/{monitor_id}")
async def status_per_monitor(monitor_id: int):
    rows = await db.pool.fetch(
        """SELECT monitor_id, status, status_code, checked_at 
        FROM monitoring_results 
        WHERE monitor_id = $1 
        ORDER BY checked_at DESC""",
        monitor_id,
    )
    return [dict(r) for r in rows]


# add monitors to the list
@router.post("", status_code=201)
async def post_monitor(body: MonitorCreate):
    row = await db.pool.fetchrow(
        """INSERT INTO monitors (name, url, interval, timeout) 
        VALUES ($1, $2, $3, $4) RETURNING *""",
        body.name,
        str(body.url),
        body.interval,
        body.timeout,
    )
    return dict(row)


# remove a monitor from list
@router.delete("/{monitor_id}", status_code=204)
async def delete_monitor(monitor_id: int):
    row = await db.pool.fetchrow(
        "DELETE FROM monitors WHERE id = $1 RETURNING id", monitor_id
    )
    if row is None:
        raise HTTPException(status_code=404, details="Monitor not found")


# pause/resume a monitor
@router.patch("/{monitor_id}")
async def status_update_monitor(monitor_id: int, body: MonitorUpdate):
    row = await db.pool.fetchrow(
        "UPDATE monitors SET status = $1 WHERE id = $2 RETURNING id",
        body.status,
        monitor_id,
    )
    if row is None:
        raise HTTPException(status_code=404, details="Monitor not found")
    return dict(row)
