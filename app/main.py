from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db
from app.routes import dev, monitor


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    app.include_router(monitor.router)
    app.include_router(dev.router)
    # task = asyncio.create_task(engine())
    yield
    # task.cancel()
    await db.close()


# the server object
app = FastAPI(lifespan=lifespan)
