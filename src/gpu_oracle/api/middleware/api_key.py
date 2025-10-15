"""Simple API key verification dependency."""
from fastapi import Depends, Header, HTTPException, status

from gpu_oracle.core.config import get_settings


async def verify_api_key(x_api_key: str | None = Header(default=None)) -> str:
    settings = get_settings()
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return x_api_key


