"""Agent 4: Risk Analyst Agent — Evidence-Grounded 8-Category Risk Audit."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Tuple

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.risk_schema import RiskAnalystOutput

logger = logging.getLogger(__name__)

RISK_SYSTEM_PROMPT = """You are an Institutional Investment Risk Analyst.
Synthesize risks strictly from the supplied Research, Financial, and News Agent findings.
Evaluate across applicable categories:
- Financial Risk
- Market Risk
- Business Risk
- Competitive Risk
- Regulatory Risk
- Geopolitical Risk
- Operational Risk
- Valuation Risk

Severity levels MUST be one of: Low, Medium, High, Critical.
Confidence status MUST be one of: confirmed, potential.
Strict Rules:
- Do NOT generate generic boilerplate risks without supporting evidence from the inputs.
- Cite concrete evidence strings and source URLs/references from the provided findings.
- Clearly distinguish confirmed risks (evidenced in current filings/news/ratios) from potential risks.
- Highlight key uncertainties and data limitations."""


class RiskAnalystAgent:
    """Agent 4: Evaluates multi-dimensional company risks grounded in upstream findings."""

    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
        research_findings: Dict[str, Any],
        financial_findings: Dict[str, Any],
        news_findings: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()

        context = {
            "company_name": company_name,
            "ticker": ticker,
            "research_findings": research_findings,
            "financial_findings": {
                k: financial_findings.get(k)
                for k in (
                    "financial_health",
                    "revenue_growth",
                    "profit_margin",
                    "roe",
                    "debt_to_equity",
                    "cash_flow_analysis",
                    "balance_sheet_summary",
                    "key_findings",
                    "limitations",
                )
            },
            "news_findings": {
                k: news_findings.get(k)
                for k in (
                    "overall_sentiment",
                    "analysis_status",
                    "negative_news",
                    "important_events",
                    "sentiment_summary",
                    "security_warnings",
                    "limitations",
                )
            },
        }

        try:
            structured, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=RISK_SYSTEM_PROMPT,
                user_prompt=json.dumps(context, default=str),
                schema_cls=RiskAnalystOutput,
                temperature=0.2,
                max_tokens=2200,
            )
            structured.data_timestamp = timestamp
            elapsed = time.perf_counter() - start
            return (
                structured.model_dump(),
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("RiskAnalystAgent failed for %s: %s", ticker, exc)
            partial = RiskAnalystOutput(
                overall_risk_level="Medium",
                risk_summary="Risk Analyst Agent failed to synthesize structured risk matrix.",
                uncertainties=[f"Agent execution failed: {type(exc).__name__}"],
                data_timestamp=timestamp,
                limitations=[str(exc)],
            ).model_dump()
            return (
                partial,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
