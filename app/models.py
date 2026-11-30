from typing import Literal

from pydantic import BaseModel, HttpUrl


class MonitorCreate(BaseModel):
    name: str
    url: HttpUrl
    interval: int = 600
    timeout: int = 5000


class MonitorUpdate(BaseModel):
    status: Literal["ACTIVE", "PAUSED"]


class LoginCredentials(BaseModel):
    password: str
