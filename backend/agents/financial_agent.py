"""Agent 2: Financial Analyst Agent — Deterministic Python Metrics + LLM Interpretation."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.financial_schema import FinancialAnalystOutput
from backend.tools.financial_data_tool import FinancialDataTool
from backend.tools.financial_metrics import compute_financial_metrics

logger = logging.getLogger(__name__)

FINANCIAL_SYSTEM_PROMPT = """You are a Senior Equity Financial Analyst.
All financial metrics and ratios have ALREADY been calculated deterministically in Python.
Responsibilities:
1. Interpret the calculated revenue growth, net profit margin, ROE, ROA, Debt-to-Equity, EPS, and free cash flow.
2. Provide concise, evidence-grounded key_findings citing exact computed numbers and reporting periods.
Strict Rules:
- NEVER recalculate, alter, or invent financial figures.
- Use only the numbers supplied in the input JSON."""


class _FinancialNarrativeOutput(BaseModel):
    key_findings: List[str] = Field(default_factory=list)


class FinancialAnalystAgent:
    """Agent 2: Retrieves financial statements, computes ratios in Python, and interprets findings."""

    def __init__(
        self,
        llm_manager: LLMManager,
        financial_data_tool: Optional[FinancialDataTool] = None,
    ):
        self.llm_manager = llm_manager
        self.financial_data_tool = financial_data_tool or FinancialDataTool()

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()

        statements = await self.financial_data_tool.get_financial_statements(clean_ticker)
        metrics = compute_financial_metrics(statements)

        if not statements.get("data_available"):
            elapsed = time.perf_counter() - start
            output = FinancialAnalystOutput(
                **metrics,
                key_findings=["Financial statement data was unavailable from Yahoo Finance."],
                data_timestamp=timestamp,
            ).model_dump()
            return (
                output,
                make_agent_meta(
                    status="Failed" if statements.get("error") else "Completed",
                    execution_time=elapsed,
                    error=statements.get("error"),
                ),
            )

        # Ask LLM only for concise analytical findings grounded in Python-computed metrics
        llm_input = {
            "company_name": company_name,
            "ticker": clean_ticker,
            "currency": metrics["currency"],
            "data_period": metrics["data_period"],
            "financial_health": metrics["financial_health"],
            "revenue": metrics["revenue"],
            "net_income": metrics["net_income"],
            "eps": metrics["eps"],
            "revenue_growth_pct": metrics["revenue_growth"],
            "net_profit_growth_pct": metrics["net_profit_growth"],
            "profit_margin_pct": metrics["profit_margin"],
            "roe_pct": metrics["roe"],
            "roa_pct": metrics["roa"],
            "debt_to_equity": metrics["debt_to_equity"],
            "cash_flow_analysis": metrics["cash_flow_analysis"],
            "balance_sheet_summary": metrics["balance_sheet_summary"],
            "limitations": metrics["limitations"],
        }

        try:
            narrative, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=FINANCIAL_SYSTEM_PROMPT,
                user_prompt=json.dumps(llm_input, default=str),
                schema_cls=_FinancialNarrativeOutput,
                temperature=0.15,
                max_tokens=1000,
            )
            output = FinancialAnalystOutput(
                **metrics,
                key_findings=narrative.key_findings,
                data_timestamp=timestamp,
            ).model_dump()
            elapsed = time.perf_counter() - start
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            # Preserve deterministic Python metrics even if LLM narrative fails!
            elapsed = time.perf_counter() - start
            logger.warning("FinancialAnalystAgent LLM narrative failed (%s); preserving computed ratios.", exc)
            limitations = list(metrics["limitations"]) + [
                f"LLM financial narrative unavailable ({type(exc).__name__}); deterministic ratios preserved."
            ]
            metrics["limitations"] = limitations
            fallback_findings = [
                f"Financial Health Rating: {metrics['financial_health']} ({metrics['data_period']})."
            ]
            if metrics["profit_margin"] is not None:
                fallback_findings.append(f"Net Profit Margin: {metrics['profit_margin']}%.")
            if metrics["revenue_growth"] is not None:
                fallback_findings.append(f"Revenue Growth: {metrics['revenue_growth']}%.")
            output = FinancialAnalystOutput(
                **metrics,
                key_findings=fallback_findings,
                data_timestamp=timestamp,
            ).model_dump()
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed, error=str(exc)),
            )
