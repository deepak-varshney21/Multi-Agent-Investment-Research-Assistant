"""User-Scoped Watchlist API Routes with Live Quote Enrichment."""

import asyncio
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import yfinance as yf

from backend.api.deps import get_current_user
from backend.api.schemas.watchlist_schema import (
    WatchlistAddRequest,
    WatchlistItemResponse,
    WatchlistListResponse,
)
from backend.db.models import User, Watchlist
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/watchlist", tags=["Watchlist"])


def _fetch_quote_sync(ticker: str) -> Dict[str, Optional[float]]:
    try:
        info = yf.Ticker(ticker).info or {}
        price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        market_cap = info.get("marketCap")
        if price is None:
            return {}
        price_f = float(price)
        prev_f = float(prev_close) if prev_close is not None else price_f
        change = round(price_f - prev_f, 2)
        change_pct = round((change / prev_f) * 100.0, 2) if prev_f else 0.0
        return {
            "current_price": round(price_f, 2),
            "daily_change": change,
            "change_pct": change_pct,
            "market_cap": float(market_cap) if market_cap is not None else None,
            "sector": info.get("sector"),
        }
    except Exception:
        return {}


async def _fetch_quote(ticker: str) -> Dict[str, Any]:
    try:
        return await asyncio.wait_for(asyncio.to_thread(_fetch_quote_sync, ticker), timeout=4.0)
    except Exception:
        return {}


@router.get("", response_model=WatchlistListResponse)
async def get_watchlist(
    include_quotes: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WatchlistListResponse:
    rows = (
        await db.scalars(
            select(Watchlist)
            .where(Watchlist.user_id == current_user.id)
            .order_by(Watchlist.added_at.desc())
        )
    ).all()

    quotes: Dict[str, Dict[str, Any]] = {}
    if include_quotes and rows:
        results = await asyncio.gather(
            *[_fetch_quote(row.ticker_symbol) for row in rows],
            return_exceptions=True,
        )
        for row, q in zip(rows, results):
            if isinstance(q, dict):
                quotes[row.ticker_symbol] = q

    items = []
    for row in rows:
        q = quotes.get(row.ticker_symbol, {})
        items.append(
            WatchlistItemResponse(
                id=row.id,
                company_name=row.company_name,
                ticker_symbol=row.ticker_symbol,
                exchange=row.exchange,
                sector=q.get("sector") or row.sector,
                added_at=row.added_at,
                current_price=q.get("current_price"),
                daily_change=q.get("daily_change"),
                change_pct=q.get("change_pct"),
                market_cap=q.get("market_cap"),
            )
        )
    return WatchlistListResponse(items=items, total=len(items))


@router.post("", response_model=WatchlistItemResponse, status_code=status.HTTP_201_CREATED)
async def add_to_watchlist(
    payload: WatchlistAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WatchlistItemResponse:
    existing = await db.scalar(
        select(Watchlist).where(
            Watchlist.user_id == current_user.id,
            Watchlist.ticker_symbol == payload.ticker_symbol,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "duplicate_watchlist_entry",
                "message": f"{payload.ticker_symbol} is already in your watchlist.",
            },
        )

    item = Watchlist(
        user_id=current_user.id,
        company_name=payload.company_name,
        ticker_symbol=payload.ticker_symbol,
        exchange=payload.exchange,
        sector=payload.sector,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)

    quote = await _fetch_quote(item.ticker_symbol)
    return WatchlistItemResponse(
        id=item.id,
        company_name=item.company_name,
        ticker_symbol=item.ticker_symbol,
        exchange=item.exchange,
        sector=quote.get("sector") or item.sector,
        added_at=item.added_at,
        current_price=quote.get("current_price"),
        daily_change=quote.get("daily_change"),
        change_pct=quote.get("change_pct"),
        market_cap=quote.get("market_cap"),
    )


@router.delete("/{ticker_symbol}")
async def remove_from_watchlist(
    ticker_symbol: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    clean = ticker_symbol.strip().upper()
    row = await db.scalar(
        select(Watchlist).where(
            Watchlist.user_id == current_user.id,
            Watchlist.ticker_symbol == clean,
        )
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": f"{clean} was not found in your watchlist."},
        )
    await db.delete(row)
    await db.commit()
    return {"success": True, "deleted_ticker": clean}
