"""App-wide settings — currently just the Anthropic API key. The key
itself is write-only: GET only ever reports whether one is set, never the
value."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from bizgraph import settings

router = APIRouter(prefix="/settings")


class UpdateSettingsRequest(BaseModel):
    anthropic_api_key: str


@router.get("")
async def get_settings() -> dict:
    return {"anthropic_api_key_set": settings.anthropic_key_is_set()}


@router.put("")
async def update_settings(req: UpdateSettingsRequest) -> dict:
    settings.save_settings(anthropic_api_key=req.anthropic_api_key.strip() or None)
    return {"anthropic_api_key_set": settings.anthropic_key_is_set()}


@router.delete("/anthropic-key")
async def clear_anthropic_key() -> dict:
    settings.save_settings(anthropic_api_key=None)
    return {"anthropic_api_key_set": False}
