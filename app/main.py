import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import config, db, checker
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

    checker.startup_handler()

    yield

    if task:
        task.cancel()

    await db.close()
    log.info("Closed!!!")


# the server object
app = FastAPI(lifespan=lifespan)


# CORS: lets the browser frontend (different origin) call this API.
# Required because the frontend runs on its own port/origin in dev and prod.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.settings.frontend_url],
    allow_credentials=True,  # allow cookies
    allow_methods=["*"],  # Any HTTP method (GET, POST, PATCH, DELETE, ...).
    allow_headers=["*"],
)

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
        raise HTTPException(status_code=503, detail="database unreachable")
