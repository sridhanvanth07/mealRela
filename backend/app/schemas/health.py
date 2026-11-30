from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    database: Literal["connected"]
    storage_mode: Literal["persistent", "ephemeral_demo"]
