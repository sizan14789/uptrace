import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db
from app.routes import dev, monitor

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
    # task = asyncio.create_task(engine())
    yield
    # task.cancel()
    await db.close()
    log.info("Closed!!!")


# the server object
app = FastAPI(lifespan=lifespan)
app.include_router(monitor.router)
app.include_router(dev.router)
