from pydantic import BaseModel, Field, HttpUrl
from typing import Any

class IngestResponse(BaseModel):
    event_id: str
    delivery_id: str | None
    duplicate: bool
    status: str

class ReplayRequest(BaseModel):
    reason: str = Field(default="Manual replay", min_length=3, max_length=500)
    actor: str = Field(default="demo-operator", min_length=1, max_length=100)

class TargetRequest(BaseModel):
    target_url: HttpUrl

class MockModeRequest(BaseModel):
    mode: str = Field(pattern="^(success|429|500|504|timeout)$")
