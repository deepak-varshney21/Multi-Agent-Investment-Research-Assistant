"""Pydantic Schemas for User-Scoped Watchlist Endpoints."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class WatchlistAddRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    ticker_symbol: str = Field(..., min_length=1, max_length=16)
    exchange: str = Field(default="NASDAQ", max_length=32)
    sector: str = Field(default="Equities", max_length=120)

    @field_validator("ticker_symbol")
    @classmethod
    def clean_ticker(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned or not all(c.isalnum() or c in ".-" for c in cleaned):
            raise ValueError("Invalid ticker symbol format.")
        return cleaned

    @field_validator("company_name")
    @classmethod
    def clean_company(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Company name must not be blank.")
        return cleaned


class WatchlistItemResponse(BaseModel):
    id: str
    company_name: str
    ticker_symbol: str
    exchange: str
    sector: str
    added_at: datetime
    current_price: Optional[float] = None
    daily_change: Optional[float] = None
    change_pct: Optional[float] = None
    market_cap: Optional[float] = None


class WatchlistListResponse(BaseModel):
    items: List[WatchlistItemResponse]
    total: int
