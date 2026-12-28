import asyncio
from fastapi import APIRouter, Request, HTTPException
from ..schemas.api import MockModeRequest

router = APIRouter()
MOCK_MODE = "success"

@router.get("/api/mock/mode")
def get_mode():
    return {"mode": MOCK_MODE}

@router.post("/api/mock/mode")
def set_mode(body: MockModeRequest):
    global MOCK_MODE
    MOCK_MODE = body.mode
    return {"mode": MOCK_MODE}

@router.post("/mock/receive")
async def receive(request: Request):
    body = await request.body()
    if MOCK_MODE == "timeout":
        await asyncio.sleep(5)
    if MOCK_MODE == "429":
        raise HTTPException(429, "Mock receiver rate limited")
    if MOCK_MODE == "500":
        raise HTTPException(500, "Mock receiver internal error")
    if MOCK_MODE == "504":
        raise HTTPException(504, "Mock receiver gateway timeout")
    return {"received": True, "bytes": len(body), "mode": MOCK_MODE}
