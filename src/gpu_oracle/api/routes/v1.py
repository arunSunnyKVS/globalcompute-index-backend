"""Versioned API routes (v1)."""
from fastapi import APIRouter, Depends

from gpu_oracle.api.middleware.api_key import verify_api_key
from gpu_oracle.api.middleware.rate_limit import rate_limit
from gpu_oracle.core.config import get_settings


router = APIRouter()


@router.get("/price")
async def get_price(
    _api_key: str = Depends(verify_api_key),
    _rl: None = Depends(rate_limit(max_requests=get_settings().rate_limit_per_minute, window=60)),
):
    # TODO: Wire to real aggregator/current price
    return {"price": None, "source": "stub"}


@router.get("/breakdown")
async def get_breakdown(
    _api_key: str = Depends(verify_api_key),
    _rl: None = Depends(rate_limit(max_requests=get_settings().rate_limit_per_minute // 2, window=60)),
):
    # TODO: Wire to provider contributions
    return {"providers": {}, "source": "stub"}


@router.get("/oracle-feed")
async def get_oracle_feed(
    _api_key: str = Depends(verify_api_key),
    _rl: None = Depends(rate_limit(max_requests=get_settings().rate_limit_per_minute // 2, window=60)),
):
    # TODO: Wire to recent updates / timeseries
    return {"events": [], "source": "stub"}


