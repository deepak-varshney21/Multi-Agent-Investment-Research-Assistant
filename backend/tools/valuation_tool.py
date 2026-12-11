"""
Deterministic Equity Valuation Engine (Python + NumPy).

Implements:
  - Trailing P/E, P/B, EV/EBITDA extraction & validation
  - 5-Year Unlevered Discounted Cash Flow (DCF) model
  - Discount rate x Terminal growth sensitivity analysis matrix
  - Comparable company multiples retrieval via yfinance
Never fabricates missing prices, cash flows, or shares outstanding.
"""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional

import numpy as np
import yfinance as yf

logger = logging.getLogger(__name__)


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        f = float(value)
        if f != f or np.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _compute_dcf_value_per_share(
    *,
    base_fcf: float,
    fcf_growth: float,
    discount_rate: float,
    terminal_growth: float,
    net_debt: float,
    shares_outstanding: float,
    forecast_years: int = 5,
) -> Optional[float]:
    """Pure mathematical DCF calculation returning intrinsic value per share."""
    if shares_outstanding <= 0 or discount_rate <= terminal_growth:
        return None

    projected_fcfs = [
        base_fcf * ((1.0 + fcf_growth) ** yr) for yr in range(1, forecast_years + 1)
    ]
    pv_fcfs = sum(
        fcf / ((1.0 + discount_rate) ** yr)
        for yr, fcf in enumerate(projected_fcfs, start=1)
    )
    terminal_value = (
        projected_fcfs[-1] * (1.0 + terminal_growth) / (discount_rate - terminal_growth)
    )
    pv_terminal = terminal_value / ((1.0 + discount_rate) ** forecast_years)
    enterprise_value = pv_fcfs + pv_terminal
    equity_value = enterprise_value - net_debt
    return round(equity_value / shares_outstanding, 2)


def _fetch_peer_snapshot_sync(peer_ticker: str) -> Optional[Dict[str, Any]]:
    try:
        tk = yf.Ticker(peer_ticker)
        info = tk.info or {}
        name = info.get("shortName") or info.get("longName")
        price = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
        if not name or price is None:
            return None
        return {
            "ticker": peer_ticker,
            "company_name": name,
            "current_price": round(price, 2),
            "pe_ratio": _safe_float(info.get("trailingPE")),
            "pb_ratio": _safe_float(info.get("priceToBook")),
            "ev_ebitda": _safe_float(info.get("enterpriseToEbitda")),
            "market_cap": _safe_float(info.get("marketCap")),
        }
    except Exception:
        return None


class ValuationTool:
    """Deterministic Python valuation toolkit."""

    async def run_valuation(
        self,
        *,
        company_info: Dict[str, Any],
        financial_metrics: Dict[str, Any],
        peer_tickers: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        limitations: List[str] = []

        if not company_info or not company_info.get("is_valid"):
            return {
                "current_price": None,
                "pe_ratio": None,
                "pb_ratio": None,
                "ev_ebitda": None,
                "dcf_intrinsic_value": None,
                "implied_upside_pct": None,
                "valuation_status": "Unavailable",
                "assumptions": {},
                "sensitivity_analysis": {},
                "peer_comparison": [],
                "currency": "USD",
                "data_timestamp": timestamp,
                "limitations": ["Company market profile unavailable; valuation cannot be computed."],
            }

        currency = company_info.get("currency") or "USD"
        current_price = _safe_float(company_info.get("current_price"))
        pe_ratio = _safe_float(company_info.get("trailing_pe"))
        pb_ratio = _safe_float(company_info.get("price_to_book"))
        ev_ebitda = _safe_float(company_info.get("enterprise_to_ebitda"))
        shares_outstanding = _safe_float(company_info.get("shares_outstanding"))
        beta = _safe_float(company_info.get("beta"))

        total_debt = _safe_float(company_info.get("total_debt"))
        total_cash = _safe_float(company_info.get("total_cash"))

        # Fallback net_debt from balance sheet summary if yfinance info omitted it
        bs = financial_metrics.get("balance_sheet_summary") or {}
        if total_debt is None:
            total_debt = _safe_float(bs.get("total_debt"))
        if total_cash is None:
            total_cash = _safe_float(bs.get("cash_and_equivalents"))

        net_debt = (
            (total_debt or 0.0) - (total_cash or 0.0)
            if (total_debt is not None or total_cash is not None)
            else 0.0
        )
        if total_debt is None and total_cash is None:
            limitations.append("Net debt assumed at 0 due to missing debt/cash balances.")

        cf = financial_metrics.get("cash_flow_analysis") or {}
        base_fcf = _safe_float(cf.get("free_cash_flow"))
        fcf_series = cf.get("fcf_series") or {}

        # Derive conservative FCF growth from historical FCF series or revenue growth
        rev_growth_pct = _safe_float(financial_metrics.get("revenue_growth"))
        historical_fcf_growth: Optional[float] = None
        valid_fcfs = [v for _, v in sorted(fcf_series.items()) if v is not None and v > 0]
        if len(valid_fcfs) >= 2:
            n_years = len(valid_fcfs) - 1
            cagr = (valid_fcfs[-1] / valid_fcfs[0]) ** (1.0 / n_years) - 1.0
            historical_fcf_growth = float(np.clip(cagr, 0.02, 0.22))
        elif rev_growth_pct is not None:
            historical_fcf_growth = float(np.clip(rev_growth_pct / 100.0, 0.02, 0.20))
        else:
            historical_fcf_growth = 0.08
            limitations.append("Defaulted 5-year FCF growth assumption to 8.0% due to limited FCF history.")

        # CAPM-inspired discount rate using beta when available (rf=4.2%, erp=5.0%)
        risk_free_rate = 0.042
        equity_risk_premium = 0.050
        if beta is not None:
            wacc = float(np.clip(risk_free_rate + beta * equity_risk_premium, 0.075, 0.14))
        else:
            wacc = 0.095
            limitations.append("Stock beta unavailable; applied standard 9.5% discount rate.")

        terminal_growth = 0.025
        if wacc <= terminal_growth:
            wacc = terminal_growth + 0.04

        dcf_intrinsic_value: Optional[float] = None
        implied_upside_pct: Optional[float] = None
        sensitivity_analysis: Dict[str, Any] = {}
        valuation_status = "Unavailable"

        if base_fcf is None or base_fcf <= 0:
            limitations.append(
                "DCF intrinsic value unavailable because latest Free Cash Flow is missing or non-positive."
            )
            if pe_ratio is not None or pb_ratio is not None or ev_ebitda is not None:
                valuation_status = "Multiples Only (DCF Unavailable)"
        elif shares_outstanding is None or shares_outstanding <= 0:
            limitations.append("DCF intrinsic value unavailable because shares outstanding is missing.")
            if pe_ratio is not None or pb_ratio is not None or ev_ebitda is not None:
                valuation_status = "Multiples Only (DCF Unavailable)"
        else:
            dcf_intrinsic_value = _compute_dcf_value_per_share(
                base_fcf=base_fcf,
                fcf_growth=historical_fcf_growth,
                discount_rate=wacc,
                terminal_growth=terminal_growth,
                net_debt=net_debt,
                shares_outstanding=shares_outstanding,
            )
            if dcf_intrinsic_value is not None and current_price is not None and current_price > 0:
                implied_upside_pct = round(
                    ((dcf_intrinsic_value - current_price) / current_price) * 100.0, 2
                )
                if implied_upside_pct >= 15.0:
                    valuation_status = "Potentially Undervalued (Model Estimate)"
                elif implied_upside_pct <= -15.0:
                    valuation_status = "Potentially Overvalued (Model Estimate)"
                else:
                    valuation_status = "Near Fair Value (Model Estimate)"
            elif dcf_intrinsic_value is not None:
                valuation_status = "DCF Computed (Current Price Unavailable)"

            # Sensitivity matrix: discount_rate x terminal_growth
            wacc_grid = [round(wacc - 0.01, 4), round(wacc, 4), round(wacc + 0.01, 4)]
            tg_grid = [0.02, 0.025, 0.03]
            matrix: Dict[str, Dict[str, Optional[float]]] = {}
            for dr in wacc_grid:
                row_key = f"wacc_{round(dr * 100, 2)}%"
                matrix[row_key] = {}
                for tg in tg_grid:
                    col_key = f"tg_{round(tg * 100, 2)}%"
                    matrix[row_key][col_key] = _compute_dcf_value_per_share(
                        base_fcf=base_fcf,
                        fcf_growth=historical_fcf_growth,
                        discount_rate=dr,
                        terminal_growth=tg,
                        net_debt=net_debt,
                        shares_outstanding=shares_outstanding,
                    )
            sensitivity_analysis = {
                "discount_rates_pct": [round(r * 100, 2) for r in wacc_grid],
                "terminal_growth_rates_pct": [round(g * 100, 2) for g in tg_grid],
                "intrinsic_value_grid": matrix,
            }

        # Comparable peer multiples
        peer_comparison: List[Dict[str, Any]] = []
        clean_peers = [
            p.strip().upper()
            for p in (peer_tickers or [])
            if p and p.strip().upper() != company_info.get("ticker")
        ][:4]
        if clean_peers:
            peer_results = await asyncio.gather(
                *[asyncio.to_thread(_fetch_peer_snapshot_sync, pt) for pt in clean_peers],
                return_exceptions=True,
            )
            for item in peer_results:
                if isinstance(item, dict):
                    peer_comparison.append(item)

        assumptions = {
            "base_free_cash_flow": base_fcf,
            "projected_5y_fcf_growth_pct": round(historical_fcf_growth * 100.0, 2),
            "discount_rate_wacc_pct": round(wacc * 100.0, 2),
            "terminal_growth_rate_pct": round(terminal_growth * 100.0, 2),
            "net_debt": round(net_debt, 2),
            "shares_outstanding": shares_outstanding,
            "forecast_years": 5,
        }

        return {
            "current_price": round(current_price, 2) if current_price is not None else None,
            "pe_ratio": round(pe_ratio, 2) if pe_ratio is not None else None,
            "pb_ratio": round(pb_ratio, 2) if pb_ratio is not None else None,
            "ev_ebitda": round(ev_ebitda, 2) if ev_ebitda is not None else None,
            "dcf_intrinsic_value": dcf_intrinsic_value,
            "implied_upside_pct": implied_upside_pct,
            "valuation_status": valuation_status,
            "assumptions": assumptions,
            "sensitivity_analysis": sensitivity_analysis,
            "peer_comparison": peer_comparison,
            "currency": currency,
            "data_timestamp": timestamp,
            "limitations": limitations,
        }
