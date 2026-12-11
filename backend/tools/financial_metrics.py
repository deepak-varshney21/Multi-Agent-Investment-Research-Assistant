"""
Deterministic Financial Calculation Engine (Python + Pandas).

All financial ratios and growth metrics are calculated strictly in Python—never by an LLM.
Missing values remain None and are never fabricated as zero.
"""

from typing import Any, Dict, List, Optional, Tuple


def _find_line_item(
    statement: Dict[str, Dict[str, Optional[float]]],
    candidates: Tuple[str, ...],
) -> Dict[str, Optional[float]]:
    """Return the first matching line item series from candidate labels (case-insensitive)."""
    if not statement:
        return {}
    lower_map = {k.lower(): k for k in statement.keys()}
    for candidate in candidates:
        matched_key = lower_map.get(candidate.lower())
        if matched_key and statement[matched_key]:
            return statement[matched_key]
    return {}


def _latest_two_non_null(series: Dict[str, Optional[float]]) -> Tuple[Optional[Tuple[str, float]], Optional[Tuple[str, float]]]:
    """Return (previous, latest) chronological non-null tuples (period, value)."""
    if not series:
        return None, None
    valid = [(p, v) for p, v in sorted(series.items()) if v is not None]
    if not valid:
        return None, None
    if len(valid) == 1:
        return None, valid[-1]
    return valid[-2], valid[-1]


def _safe_growth_pct(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    """
    Compute percentage growth: (Current - Previous) / Previous * 100.
    Uses abs(Previous) when Previous < 0? Wait: standard formula requires Previous != 0;
    if Previous <= 0 we handle negative base transparently.
    """
    if current is None or previous is None or previous == 0:
        return None
    if previous < 0:
        return round(((current - previous) / abs(previous)) * 100.0, 2)
    return round(((current - previous) / previous) * 100.0, 2)


def _safe_ratio_pct(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return round((numerator / denominator) * 100.0, 2)


def compute_financial_metrics(statements_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute deterministic financial performance & health metrics from annual
    (or quarterly fallback) statements.
    """
    limitations: List[str] = list(statements_payload.get("limitations") or [])
    currency = statements_payload.get("currency") or "USD"

    annual = statements_payload.get("annual") or {}
    quarterly = statements_payload.get("quarterly") or {}

    if annual.get("income_statement"):
        basis = "Annual"
        inc = annual.get("income_statement") or {}
        bal = annual.get("balance_sheet") or {}
        cf = annual.get("cash_flow") or {}
    elif quarterly.get("income_statement"):
        basis = "Quarterly (Annual unavailable)"
        inc = quarterly.get("income_statement") or {}
        bal = quarterly.get("balance_sheet") or {}
        cf = quarterly.get("cash_flow") or {}
        limitations.append("Using quarterly statements because annual statements were unavailable.")
    else:
        return {
            "revenue": {},
            "net_income": {},
            "eps": {},
            "revenue_growth": None,
            "net_profit_growth": None,
            "profit_margin": None,
            "roe": None,
            "roa": None,
            "debt_to_equity": None,
            "cash_flow_analysis": {},
            "balance_sheet_summary": {},
            "financial_health": "Insufficient Data",
            "data_period": "Unavailable",
            "currency": currency,
            "limitations": limitations + ["No income statement data available to calculate metrics."],
        }

    revenue_series = _find_line_item(inc, ("Total Revenue", "Operating Revenue", "Revenue"))
    net_income_series = _find_line_item(
        inc,
        ("Net Income", "Net Income Common Stockholders", "Net Income Including Noncontrolling Interests"),
    )
    eps_series = _find_line_item(inc, ("Diluted EPS", "Basic EPS"))
    equity_series = _find_line_item(
        bal,
        ("Stockholders Equity", "Total Equity Gross Minority Interest", "Common Stock Equity"),
    )
    assets_series = _find_line_item(bal, ("Total Assets",))
    debt_series = _find_line_item(bal, ("Total Debt", "Long Term Debt And Capital Lease Obligation", "Long Term Debt"))
    cash_series = _find_line_item(bal, ("Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"))
    ocf_series = _find_line_item(cf, ("Operating Cash Flow", "Cash Flow From Continuing Operating Activities"))
    capex_series = _find_line_item(cf, ("Capital Expenditure", "Capital Expenditures"))
    fcf_series = _find_line_item(cf, ("Free Cash Flow",))

    prev_rev, latest_rev = _latest_two_non_null(revenue_series)
    prev_ni, latest_ni = _latest_two_non_null(net_income_series)
    prev_eq, latest_eq = _latest_two_non_null(equity_series)
    prev_assets, latest_assets = _latest_two_non_null(assets_series)
    _, latest_debt = _latest_two_non_null(debt_series)
    _, latest_cash = _latest_two_non_null(cash_series)
    _, latest_ocf = _latest_two_non_null(ocf_series)
    _, latest_capex = _latest_two_non_null(capex_series)
    _, latest_fcf = _latest_two_non_null(fcf_series)

    # Fallback Free Cash Flow = Operating Cash Flow - abs(CapEx)
    if latest_fcf is None and latest_ocf is not None and latest_capex is not None:
        fcf_val = latest_ocf[1] - abs(latest_capex[1])
        latest_fcf = (latest_ocf[0], fcf_val)

    # Revenue Growth = (Current Revenue - Previous Revenue) / Previous Revenue * 100
    revenue_growth = _safe_growth_pct(
        latest_rev[1] if latest_rev else None,
        prev_rev[1] if prev_rev else None,
    )
    if revenue_growth is None:
        limitations.append("Revenue growth could not be computed (requires at least two periods).")

    # Net Profit Growth
    net_profit_growth = _safe_growth_pct(
        latest_ni[1] if latest_ni else None,
        prev_ni[1] if prev_ni else None,
    )
    if prev_ni and prev_ni[1] < 0:
        limitations.append("Prior period net income was negative; net profit growth uses absolute denominator.")

    # Net Profit Margin = (Net Income / Revenue) * 100
    profit_margin = _safe_ratio_pct(
        latest_ni[1] if latest_ni else None,
        latest_rev[1] if latest_rev else None,
    )

    # ROE = (Net Income / Average Shareholders' Equity) * 100
    avg_equity: Optional[float] = None
    if latest_eq and prev_eq:
        avg_equity = (latest_eq[1] + prev_eq[1]) / 2.0
    elif latest_eq:
        avg_equity = latest_eq[1]
        limitations.append("ROE computed using ending shareholders' equity (prior period equity unavailable).")

    roe: Optional[float] = None
    if avg_equity is not None and avg_equity <= 0:
        limitations.append("ROE omitted because average shareholders' equity is non-positive.")
    else:
        roe = _safe_ratio_pct(latest_ni[1] if latest_ni else None, avg_equity)

    # ROA = (Net Income / Average Total Assets) * 100
    avg_assets: Optional[float] = None
    if latest_assets and prev_assets:
        avg_assets = (latest_assets[1] + prev_assets[1]) / 2.0
    elif latest_assets:
        avg_assets = latest_assets[1]
    roa = _safe_ratio_pct(latest_ni[1] if latest_ni else None, avg_assets)

    # Debt-to-Equity = Total Debt / Shareholders' Equity
    debt_to_equity: Optional[float] = None
    if latest_debt is not None and latest_eq is not None:
        if latest_eq[1] <= 0:
            limitations.append("Debt-to-Equity omitted because shareholders' equity is non-positive.")
        else:
            debt_to_equity = round(latest_debt[1] / latest_eq[1], 3)
    else:
        limitations.append("Debt-to-Equity could not be computed due to missing debt or equity balance.")

    # Period label
    periods = sorted(set(revenue_series.keys()) | set(net_income_series.keys()))
    data_period = (
        f"{basis}: {periods[0]} to {periods[-1]} ({len(periods)} periods)"
        if periods
        else basis
    )

    # Deterministic financial health classification
    health_score = 0
    checks = 0
    if profit_margin is not None:
        checks += 1
        if profit_margin >= 15:
            health_score += 2
        elif profit_margin >= 5:
            health_score += 1
    if revenue_growth is not None:
        checks += 1
        if revenue_growth >= 10:
            health_score += 2
        elif revenue_growth >= 0:
            health_score += 1
    if roe is not None:
        checks += 1
        if roe >= 15:
            health_score += 2
        elif roe >= 8:
            health_score += 1
    if debt_to_equity is not None:
        checks += 1
        if debt_to_equity <= 0.6:
            health_score += 2
        elif debt_to_equity <= 1.5:
            health_score += 1
    if latest_fcf is not None:
        checks += 1
        if latest_fcf[1] > 0:
            health_score += 2

    if checks == 0:
        financial_health = "Insufficient Data"
    else:
        ratio = health_score / (checks * 2)
        if ratio >= 0.78:
            financial_health = "Strong"
        elif ratio >= 0.55:
            financial_health = "Healthy"
        elif ratio >= 0.35:
            financial_health = "Moderate"
        else:
            financial_health = "Fragile"

    cash_flow_analysis = {
        "latest_period": latest_ocf[0] if latest_ocf else (latest_fcf[0] if latest_fcf else None),
        "operating_cash_flow": latest_ocf[1] if latest_ocf else None,
        "capital_expenditure": abs(latest_capex[1]) if latest_capex else None,
        "free_cash_flow": latest_fcf[1] if latest_fcf else None,
        "fcf_series": fcf_series,
        "fcf_margin_pct": _safe_ratio_pct(
            latest_fcf[1] if latest_fcf else None,
            latest_rev[1] if latest_rev else None,
        ),
    }

    balance_sheet_summary = {
        "latest_period": latest_eq[0] if latest_eq else None,
        "total_assets": latest_assets[1] if latest_assets else None,
        "shareholders_equity": latest_eq[1] if latest_eq else None,
        "total_debt": latest_debt[1] if latest_debt else None,
        "cash_and_equivalents": latest_cash[1] if latest_cash else None,
        "net_debt": (
            round(latest_debt[1] - latest_cash[1], 2)
            if (latest_debt is not None and latest_cash is not None)
            else None
        ),
    }

    return {
        "revenue": revenue_series,
        "net_income": net_income_series,
        "eps": eps_series,
        "revenue_growth": revenue_growth,
        "net_profit_growth": net_profit_growth,
        "profit_margin": profit_margin,
        "roe": roe,
        "roa": roa,
        "debt_to_equity": debt_to_equity,
        "cash_flow_analysis": cash_flow_analysis,
        "balance_sheet_summary": balance_sheet_summary,
        "financial_health": financial_health,
        "data_period": data_period,
        "currency": currency,
        "limitations": limitations,
    }
