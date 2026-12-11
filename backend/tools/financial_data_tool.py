"""Financial Statement Retrieval Tool using yfinance (Async-safe)."""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


def _df_to_clean_records(df: Optional[pd.DataFrame]) -> Dict[str, Dict[str, Optional[float]]]:
    """
    Convert a yfinance statement DataFrame (rows=line items, cols=Timestamp periods)
    into {line_item_name: {YYYY-MM-DD: float_or_None}} sorted chronologically ascending.
    """
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return {}

    cols = sorted(list(df.columns))
    result: Dict[str, Dict[str, Optional[float]]] = {}
    for row_label in df.index:
        row_key = str(row_label).strip()
        period_map: Dict[str, Optional[float]] = {}
        for col in cols:
            period_str = (
                col.strftime("%Y-%m-%d")
                if hasattr(col, "strftime")
                else str(col)[:10]
            )
            raw_val = df.loc[row_label, col]
            if pd.isna(raw_val):
                period_map[period_str] = None
            else:
                try:
                    period_map[period_str] = float(raw_val)
                except (TypeError, ValueError):
                    period_map[period_str] = None
        result[row_key] = period_map
    return result


def _fetch_statements_sync(ticker: str) -> Dict[str, Any]:
    tk = yf.Ticker(ticker)
    info = tk.info or {}
    annual_income = tk.income_stmt
    annual_balance = tk.balance_sheet
    annual_cashflow = tk.cashflow
    quarterly_income = tk.quarterly_income_stmt
    quarterly_balance = tk.quarterly_balance_sheet
    quarterly_cashflow = tk.quarterly_cashflow

    return {
        "currency": info.get("financialCurrency") or info.get("currency") or "USD",
        "company_name": info.get("longName") or info.get("shortName") or ticker,
        "annual": {
            "income_statement": _df_to_clean_records(annual_income),
            "balance_sheet": _df_to_clean_records(annual_balance),
            "cash_flow": _df_to_clean_records(annual_cashflow),
        },
        "quarterly": {
            "income_statement": _df_to_clean_records(quarterly_income),
            "balance_sheet": _df_to_clean_records(quarterly_balance),
            "cash_flow": _df_to_clean_records(quarterly_cashflow),
        },
    }


class FinancialDataTool:
    """Async retriever for annual and quarterly financial statements via yfinance."""

    async def get_financial_statements(self, ticker: str) -> Dict[str, Any]:
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()
        limitations: List[str] = []

        try:
            payload = await asyncio.wait_for(
                asyncio.to_thread(_fetch_statements_sync, clean_ticker),
                timeout=15.0,
            )
        except asyncio.TimeoutError:
            return {
                "ticker": clean_ticker,
                "currency": "USD",
                "annual": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
                "quarterly": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
                "data_available": False,
                "timestamp": timestamp,
                "limitations": [f"Timed out retrieving financial statements for {clean_ticker}."],
                "error": "Timeout fetching financial statements.",
            }
        except Exception:
            logger.warning("Failed fetching yfinance financial statements for %s", clean_ticker)
            return {
                "ticker": clean_ticker,
                "currency": "USD",
                "annual": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
                "quarterly": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
                "data_available": False,
                "timestamp": timestamp,
                "limitations": [f"Unable to retrieve financial statements for {clean_ticker}."],
                "error": "Financial statement retrieval failed.",
            }

        annual_inc = payload["annual"]["income_statement"]
        quarterly_inc = payload["quarterly"]["income_statement"]
        has_annual = bool(annual_inc)
        has_quarterly = bool(quarterly_inc)

        if not has_annual:
            limitations.append("Annual financial statements unavailable from Yahoo Finance.")
        if not has_quarterly:
            limitations.append("Quarterly financial statements unavailable from Yahoo Finance.")

        return {
            "ticker": clean_ticker,
            "company_name": payload["company_name"],
            "currency": payload["currency"],
            "annual": payload["annual"],
            "quarterly": payload["quarterly"],
            "data_available": has_annual or has_quarterly,
            "timestamp": timestamp,
            "source_url": f"https://finance.yahoo.com/quote/{clean_ticker}/financials",
            "limitations": limitations,
            "error": None,
        }
