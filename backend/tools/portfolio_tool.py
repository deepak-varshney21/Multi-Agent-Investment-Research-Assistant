"""
Deterministic Portfolio Analytics & Risk Engine (Python + Pandas + NumPy).

Executes only when user supplies portfolio holdings; otherwise skips cleanly.
Never invents holdings or presents historical returns as guaranteed future returns.
"""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

RISK_FREE_RATE = 0.042  # 4.2% annualized proxy (US 10Y / Treasury reference)


def _fetch_portfolio_market_data_sync(tickers: List[str]) -> Dict[str, Any]:
    profiles: Dict[str, Dict[str, Any]] = {}
    for t in tickers:
        try:
            tk = yf.Ticker(t)
            info = tk.info or {}
            price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
            profiles[t] = {
                "company_name": info.get("shortName") or info.get("longName") or t,
                "sector": info.get("sector") or "Unknown",
                "current_price": float(price) if price is not None else None,
            }
        except Exception:
            profiles[t] = {"company_name": t, "sector": "Unknown", "current_price": None}

    history_df = pd.DataFrame()
    try:
        raw = yf.download(tickers, period="1y", progress=False, auto_adjust=True)
        if isinstance(raw, pd.DataFrame) and not raw.empty:
            if "Close" in raw.columns:
                close_df = raw["Close"]
                if isinstance(close_df, pd.Series):
                    history_df = close_df.to_frame(name=tickers[0])
                else:
                    history_df = close_df
            elif len(tickers) == 1 and "Adj Close" in raw.columns:
                history_df = raw["Adj Close"].to_frame(name=tickers[0])
    except Exception:
        logger.warning("Failed downloading 1y historical prices for portfolio tickers=%s", tickers)

    return {"profiles": profiles, "history": history_df}


class PortfolioTool:
    """Deterministic Python portfolio analyzer."""

    async def analyze_portfolio(
        self,
        holdings: Optional[List[Dict[str, Any]]],
    ) -> Dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        if not holdings:
            return {
                "available": False,
                "status_message": "No portfolio holdings provided; portfolio analysis skipped.",
                "total_value": None,
                "total_cost_basis": None,
                "total_return_pct": None,
                "asset_allocation": {},
                "sector_concentration": {},
                "annualized_return_pct": None,
                "annualized_volatility_pct": None,
                "sharpe_ratio": None,
                "correlation_matrix": {},
                "diversification_issues": [],
                "concentration_risks": [],
                "holdings": [],
                "data_timestamp": timestamp,
                "limitations": ["Portfolio holdings were omitted by user."],
            }

        normalized_holdings: List[Dict[str, Any]] = []
        for item in holdings:
            t = str(item.get("ticker") or "").strip().upper()
            qty = float(item.get("quantity") or 0)
            avg_price = float(item.get("average_price") or 0)
            if t and qty > 0 and avg_price > 0:
                normalized_holdings.append(
                    {"ticker": t, "quantity": qty, "average_price": avg_price}
                )

        if not normalized_holdings:
            return {
                "available": False,
                "status_message": "Provided portfolio holdings were invalid or empty.",
                "holdings": [],
                "data_timestamp": timestamp,
                "limitations": ["Valid positive quantity and average_price are required."],
            }

        tickers = list(dict.fromkeys(h["ticker"] for h in normalized_holdings))
        limitations: List[str] = []

        try:
            market_data = await asyncio.wait_for(
                asyncio.to_thread(_fetch_portfolio_market_data_sync, tickers),
                timeout=15.0,
            )
        except Exception:
            return {
                "available": False,
                "status_message": "Unable to fetch market prices for portfolio holdings.",
                "holdings": [],
                "data_timestamp": timestamp,
                "limitations": ["Market data retrieval timed out or failed for portfolio."],
            }

        profiles = market_data["profiles"]
        history_df: pd.DataFrame = market_data["history"]

        analyzed_holdings: List[Dict[str, Any]] = []
        total_value = 0.0
        total_cost_basis = 0.0
        sector_totals: Dict[str, float] = {}

        for h in normalized_holdings:
            t = h["ticker"]
            prof = profiles.get(t, {})
            curr_price = prof.get("current_price")
            cost_basis = h["quantity"] * h["average_price"]
            total_cost_basis += cost_basis

            if curr_price is not None:
                mkt_val = h["quantity"] * curr_price
                total_value += mkt_val
                ret_pct = round(((curr_price - h["average_price"]) / h["average_price"]) * 100.0, 2)
                sec = prof.get("sector") or "Unknown"
                sector_totals[sec] = sector_totals.get(sec, 0.0) + mkt_val
            else:
                mkt_val = None
                ret_pct = None
                limitations.append(f"Current market price unavailable for portfolio holding {t}.")

            analyzed_holdings.append(
                {
                    "ticker": t,
                    "company_name": prof.get("company_name") or t,
                    "sector": prof.get("sector") or "Unknown",
                    "quantity": h["quantity"],
                    "average_price": round(h["average_price"], 2),
                    "current_price": round(curr_price, 2) if curr_price is not None else None,
                    "market_value": round(mkt_val, 2) if mkt_val is not None else None,
                    "weight_pct": None,
                    "unrealized_return_pct": ret_pct,
                }
            )

        asset_allocation: Dict[str, float] = {}
        sector_concentration: Dict[str, float] = {}
        concentration_risks: List[str] = []
        diversification_issues: List[str] = []

        if total_value > 0:
            for row in analyzed_holdings:
                if row["market_value"] is not None:
                    weight = round((row["market_value"] / total_value) * 100.0, 2)
                    row["weight_pct"] = weight
                    asset_allocation[row["ticker"]] = weight
                    if weight > 25.0:
                        concentration_risks.append(
                            f"Single-stock concentration: {row['ticker']} represents {weight}% of portfolio value (>25% threshold)."
                        )

            for sec, val in sector_totals.items():
                sec_w = round((val / total_value) * 100.0, 2)
                sector_concentration[sec] = sec_w
                if sec_w > 35.0:
                    concentration_risks.append(
                        f"Sector concentration: {sec} accounts for {sec_w}% of portfolio (>35% threshold)."
                    )

        if len(analyzed_holdings) < 5:
            diversification_issues.append(
                f"Low holding count ({len(analyzed_holdings)} positions); idiosyncratic company risk remains elevated."
            )
        if len(sector_concentration) == 1 and sector_concentration:
            only_sec = next(iter(sector_concentration.keys()))
            diversification_issues.append(
                f"Zero cross-sector diversification: 100% of valued holdings sit in {only_sec}."
            )

        total_return_pct = (
            round(((total_value - total_cost_basis) / total_cost_basis) * 100.0, 2)
            if total_value > 0 and total_cost_basis > 0
            else None
        )

        # Historical returns, volatility, Sharpe, and correlation matrix
        annualized_return_pct: Optional[float] = None
        annualized_volatility_pct: Optional[float] = None
        sharpe_ratio: Optional[float] = None
        correlation_matrix: Dict[str, Dict[str, float]] = {}

        if not history_df.empty and total_value > 0:
            available_cols = [c for c in tickers if c in history_df.columns]
            if available_cols:
                returns_df = history_df[available_cols].pct_change().dropna()
                if len(returns_df) >= 20:
                    weights_vec = np.array(
                        [asset_allocation.get(c, 0.0) / 100.0 for c in available_cols],
                        dtype=float,
                    )
                    w_sum = weights_vec.sum()
                    if w_sum > 0:
                        weights_vec = weights_vec / w_sum
                        port_daily_ret = returns_df.values @ weights_vec
                        ann_ret = float(np.mean(port_daily_ret) * 252.0)
                        ann_vol = float(np.std(port_daily_ret, ddof=1) * np.sqrt(252.0))
                        annualized_return_pct = round(ann_ret * 100.0, 2)
                        annualized_volatility_pct = round(ann_vol * 100.0, 2)
                        if ann_vol > 0:
                            sharpe_ratio = round((ann_ret - RISK_FREE_RATE) / ann_vol, 2)

                    if len(available_cols) >= 2:
                        corr = returns_df.corr().round(3)
                        for r_t in corr.index:
                            correlation_matrix[r_t] = {
                                c_t: float(corr.loc[r_t, c_t])
                                for c_t in corr.columns
                                if not pd.isna(corr.loc[r_t, c_t])
                            }
                            for c_t in corr.columns:
                                if r_t < c_t and corr.loc[r_t, c_t] >= 0.75:
                                    diversification_issues.append(
                                        f"High 1Y return correlation ({corr.loc[r_t, c_t]:.2f}) between {r_t} and {c_t}."
                                    )
                else:
                    limitations.append("Insufficient 1-year daily return observations for volatility/Sharpe calculation.")
        else:
            limitations.append("Historical price series unavailable for volatility, Sharpe, and correlation computation.")

        return {
            "available": True,
            "status_message": "Portfolio analysis completed using live Yahoo Finance market prices and 1-year historical returns.",
            "total_value": round(total_value, 2) if total_value > 0 else None,
            "total_cost_basis": round(total_cost_basis, 2),
            "total_return_pct": total_return_pct,
            "asset_allocation": asset_allocation,
            "sector_concentration": sector_concentration,
            "annualized_return_pct": annualized_return_pct,
            "annualized_volatility_pct": annualized_volatility_pct,
            "sharpe_ratio": sharpe_ratio,
            "correlation_matrix": correlation_matrix,
            "diversification_issues": diversification_issues,
            "concentration_risks": concentration_risks,
            "holdings": analyzed_holdings,
            "data_timestamp": timestamp,
            "limitations": limitations,
        }
