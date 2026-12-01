from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.auth import verify_session
from app.models import MonitorCreate, MonitorUpdate

router = APIRouter(
    prefix="/monitors", tags=["monitors"], dependencies=[Depends(verify_session)]
)


# all monitors list with latest status
@router.get("/")
async def monitors():
    rows = await db.pool.fetch(
        """SELECT m.id, m.name, m.url, m.status, m.interval, m.timeout, r.status as last_status, r.status_code, r.checked_at
           FROM monitors m
           LEFT JOIN LATERAL (
             SELECT status, status_code, checked_at
             FROM monitoring_results
             WHERE monitor_id = m.id
             ORDER BY checked_at DESC
             LIMIT 1
           ) r ON true
           ORDER BY m.created_at DESC"""
    )
    return [dict(r) for r in rows]


# single monitor info
@router.get("/{monitor_id}")
async def monitor_by_id(monitor_id: int):
    row = await db.pool.fetchrow(
        """SELECT m.*, r.status AS last_status, r.status_code, r.checked_at
           FROM monitors m
           LEFT JOIN LATERAL (
             SELECT status, status_code, checked_at
             FROM monitoring_results
             WHERE monitor_id = m.id
             ORDER BY checked_at DESC
             LIMIT 1
           ) r ON true
           WHERE m.id = $1""",
        monitor_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return dict(row)


# single monitor history
@router.get("/{id}/history")
async def history_per_monitor(id: int):
    rows = await db.pool.fetch(
        """SELECT monitor_id, status, status_code, error, checked_at 
        FROM monitoring_results 
        WHERE monitor_id = $1 
        ORDER BY checked_at DESC LIMIT 50""",
        id,
    )
    return [dict(r) for r in rows]


# add monitors to the list
@router.post("/", status_code=201)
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
        raise HTTPException(status_code=404, detail="Monitor not found")


# pause/resume a monitor
@router.patch("/{monitor_id}")
async def status_update_monitor(monitor_id: int, body: MonitorUpdate):
    row = await db.pool.fetchrow(
        "UPDATE monitors SET status = $1 WHERE id = $2 RETURNING id",
        body.status,
        monitor_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return dict(row)


# uptime check
@router.get("/{monitor_id}/uptime")
async def uptime_percentage(monitor_id: int, hours: int = 24):
    monitor = await db.pool.fetchval(
        "SELECT id FROM monitors WHERE id = $1", monitor_id
    )
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor not found")

    row = await db.pool.fetchrow(
        """SELECT
             COUNT(*) AS total,
             COUNT(*) FILTER (WHERE status = 'UP') AS up
           FROM monitoring_results
           WHERE monitor_id = $1
             AND checked_at > NOW() - ($2 || ' hours')::interval""",
        monitor_id,
        str(hours),
    )

    if row["total"] == 0:
        return {"monitor_id": monitor_id, "hours": hours, "uptime": None}

    return {
        "monitor_id": monitor_id,
        "hours": hours,
        "uptime": round(row["up"] * 100 / row["total"], 2),
        "total_checks": row["total"],
        "up_checks": row["up"],
    }
