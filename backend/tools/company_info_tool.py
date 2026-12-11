"""Company Overview & Metadata Tool powered by yfinance (Async-safe)."""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Dict, Optional

import yfinance as yf

logger = logging.getLogger(__name__)


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        if f != f:  # NaN check
            return None
        return f
    except (TypeError, ValueError):
        return None


def _fetch_yf_info_sync(ticker: str) -> Dict[str, Any]:
    tk = yf.Ticker(ticker)
    info = tk.info or {}
    return dict(info)


class CompanyInfoTool:
    """Async wrapper retrieving structured company metadata from Yahoo Finance via yfinance."""

    async def get_company_info(self, ticker: str) -> Dict[str, Any]:
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()

        if not clean_ticker or not all(c.isalnum() or c in ".-" for c in clean_ticker):
            return {
                "is_valid": False,
                "ticker": clean_ticker,
                "error": f"Invalid ticker symbol format: '{ticker}'.",
                "timestamp": timestamp,
            }

        try:
            info = await asyncio.wait_for(
                asyncio.to_thread(_fetch_yf_info_sync, clean_ticker),
                timeout=12.0,
            )
        except asyncio.TimeoutError:
            return {
                "is_valid": False,
                "ticker": clean_ticker,
                "error": f"Timed out fetching Yahoo Finance profile for '{clean_ticker}'.",
                "timestamp": timestamp,
            }
        except Exception:
            logger.warning("yfinance info fetch failed for ticker=%s", clean_ticker)
            return {
                "is_valid": False,
                "ticker": clean_ticker,
                "error": f"Unable to retrieve company profile for '{clean_ticker}'.",
                "timestamp": timestamp,
            }

        company_name = info.get("longName") or info.get("shortName")
        quote_type = info.get("quoteType")
        current_price = _safe_float(
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or info.get("previousClose")
        )

        # Detect nonexistent/empty ticker responses from yfinance
        if not company_name and current_price is None and not info.get("sector"):
            return {
                "is_valid": False,
                "ticker": clean_ticker,
                "error": f"Ticker '{clean_ticker}' was not found or returned empty market data.",
                "timestamp": timestamp,
            }

        return {
            "is_valid": True,
            "ticker": clean_ticker,
            "company_name": company_name or clean_ticker,
            "quote_type": quote_type or "EQUITY",
            "sector": info.get("sector") or "Unknown",
            "industry": info.get("industry") or "Unknown",
            "country": info.get("country") or "Unknown",
            "website": info.get("website") or "",
            "currency": info.get("currency") or "USD",
            "financial_currency": info.get("financialCurrency") or info.get("currency") or "USD",
            "business_summary": info.get("longBusinessSummary") or "",
            "employees": info.get("fullTimeEmployees"),
            "current_price": current_price,
            "market_cap": _safe_float(info.get("marketCap")),
            "shares_outstanding": _safe_float(info.get("sharesOutstanding")),
            "trailing_pe": _safe_float(info.get("trailingPE")),
            "forward_pe": _safe_float(info.get("forwardPE")),
            "price_to_book": _safe_float(info.get("priceToBook")),
            "enterprise_to_ebitda": _safe_float(info.get("enterpriseToEbitda")),
            "beta": _safe_float(info.get("beta")),
            "total_debt": _safe_float(info.get("totalDebt")),
            "total_cash": _safe_float(info.get("totalCash")),
            "ebitda": _safe_float(info.get("ebitda")),
            "exchange": info.get("exchange") or "",
            "source_url": f"https://finance.yahoo.com/quote/{clean_ticker}",
            "timestamp": timestamp,
            "error": None,
        }
