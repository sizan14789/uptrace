import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app import config, db
from app.routes import auth, dev, monitor
from app.scheduler import engine

# logger configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    # local date & time, level and the message
)

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting!!!")
    await db.connect()

    task = None
    if config.settings.env == "prod":
        task = asyncio.create_task(engine())

    yield

    if task:
        task.cancel()

    await db.close()
    log.info("Closed!!!")


# the server object
app = FastAPI(lifespan=lifespan)

app.include_router(auth.router)
app.include_router(monitor.router)
app.include_router(dev.router)


@app.get("/health", status_code=200)
async def health():
    try:
        await db.pool.fetchval("SELECT 1")
        return {"status": "ok", "db": "ok"}
    except Exception:
        log.exception("health check failed")
        raise HTTPException(status_code=503, details="database unreachable")
