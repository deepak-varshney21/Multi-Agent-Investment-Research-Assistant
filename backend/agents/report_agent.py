"""Agent 7: Report Generator Agent — Senior Investment Research Report Writer."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.report_schema import FinalReportOutput
from backend.schemas.research_schema import SourceItem

logger = logging.getLogger(__name__)

REPORT_SYSTEM_PROMPT = """You are the Senior Investment Research Report Writer synthesizing an institutional equity research dossier.
Combine inputs from the Research, Financial, News & Sentiment, Risk, Valuation, and (if available) Portfolio agents.
Responsibilities:
1. Write a clear, concise executive_summary.
2. Synthesize company_overview, business_model_analysis, financial_performance, news_sentiment_analysis, risk_assessment, valuation_analysis, and portfolio_analysis (null if unavailable).
3. Frame bullish_scenario and bearish_scenario without guaranteeing investment outcomes.
4. List distinct key_findings without unnecessary repetition.
5. Explicitly surface conflicting_conclusions between agents (e.g., strong fundamentals vs. high valuation or high regulatory risk).
6. Preserve all research_limitations and exact source URLs.
Strict Rules:
- Preserve exact financial ratios, prices, and DCF numbers from the agent inputs—never alter or invent figures.
- Clearly distinguish factual historical data from valuation assumptions.
- Never issue guaranteed buy/sell promises or guaranteed return projections."""


class ReportGeneratorAgent:
    """Agent 7: Synthesizes all agent outputs into a unified, source-attributed institutional report."""

    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager

    @staticmethod
    def _collect_all_sources(
        research_findings: Dict[str, Any],
        news_findings: Dict[str, Any],
    ) -> List[SourceItem]:
        sources: List[SourceItem] = []
        seen = set()
        for raw in (research_findings.get("sources") or []) + (news_findings.get("sources") or []):
            if isinstance(raw, dict):
                url = raw.get("url") or ""
                if url and url not in seen:
                    seen.add(url)
                    sources.append(SourceItem.model_validate(raw))
        return sources

    @staticmethod
    def _collect_all_limitations(
        research_findings: Dict[str, Any],
        financial_findings: Dict[str, Any],
        news_findings: Dict[str, Any],
        risk_findings: Dict[str, Any],
        valuation_findings: Dict[str, Any],
        portfolio_findings: Dict[str, Any],
        agent_errors: Dict[str, str],
    ) -> List[str]:
        combined: List[str] = []
        for payload in (
            research_findings,
            financial_findings,
            news_findings,
            risk_findings,
            valuation_findings,
            portfolio_findings,
        ):
            for lim in (payload or {}).get("limitations") or []:
                if lim and lim not in combined:
                    combined.append(lim)
        for warn in (news_findings or {}).get("security_warnings") or []:
            if warn and warn not in combined:
                combined.append(warn)
        for agent_name, err_msg in (agent_errors or {}).items():
            note = f"{agent_name} error: {err_msg}"
            if note not in combined:
                combined.append(note)
        return combined

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
        research_type: str,
        research_findings: Dict[str, Any],
        financial_findings: Dict[str, Any],
        news_findings: Dict[str, Any],
        risk_findings: Dict[str, Any],
        valuation_findings: Dict[str, Any],
        portfolio_findings: Dict[str, Any],
        agent_errors: Optional[Dict[str, str]] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()
        clean_ticker = ticker.strip().upper()
        errors_map = agent_errors or {}

        all_sources = self._collect_all_sources(research_findings, news_findings)
        all_limitations = self._collect_all_limitations(
            research_findings,
            financial_findings,
            news_findings,
            risk_findings,
            valuation_findings,
            portfolio_findings,
            errors_map,
        )
        is_partial = bool(errors_map)

        metrics_snapshot = {
            "current_price": valuation_findings.get("current_price"),
            "dcf_intrinsic_value": valuation_findings.get("dcf_intrinsic_value"),
            "implied_upside_pct": valuation_findings.get("implied_upside_pct"),
            "pe_ratio": valuation_findings.get("pe_ratio"),
            "pb_ratio": valuation_findings.get("pb_ratio"),
            "ev_ebitda": valuation_findings.get("ev_ebitda"),
            "revenue_growth_pct": financial_findings.get("revenue_growth"),
            "profit_margin_pct": financial_findings.get("profit_margin"),
            "roe_pct": financial_findings.get("roe"),
            "debt_to_equity": financial_findings.get("debt_to_equity"),
            "financial_health": financial_findings.get("financial_health"),
            "overall_sentiment": news_findings.get("overall_sentiment"),
            "overall_risk_level": risk_findings.get("overall_risk_level"),
            "currency": valuation_findings.get("currency") or financial_findings.get("currency") or "USD",
        }

        compact_news_items = [
            {
                "headline": item.get("headline"),
                "sentiment": item.get("sentiment"),
                "summary": str(item.get("summary") or "")[:140],
            }
            for item in (
                (news_findings.get("positive_news") or [])[:2]
                + (news_findings.get("negative_news") or [])[:2]
                + (news_findings.get("neutral_news") or [])[:2]
            )
            if isinstance(item, dict)
        ]

        context = {
            "company_name": company_name,
            "ticker": clean_ticker,
            "research_type": research_type,
            "key_metrics_snapshot": metrics_snapshot,
            "research_summary": {
                "business_overview": str(research_findings.get("business_overview") or "")[:550],
                "business_model": str(research_findings.get("business_model") or "")[:400],
                "products": (research_findings.get("products") or [])[:6],
                "industry": research_findings.get("industry"),
                "competitors": (research_findings.get("competitors") or [])[:5],
                "growth_opportunities": (research_findings.get("growth_opportunities") or [])[:4],
                "recent_developments": (research_findings.get("recent_developments") or [])[:4],
            },
            "financial_summary": {
                "data_period": financial_findings.get("data_period"),
                "financial_health": financial_findings.get("financial_health"),
                "key_findings": (financial_findings.get("key_findings") or [])[:5],
            },
            "news_summary": {
                "overall_sentiment": news_findings.get("overall_sentiment"),
                "analysis_status": news_findings.get("analysis_status"),
                "sentiment_summary": str(news_findings.get("sentiment_summary") or "")[:450],
                "important_events": (news_findings.get("important_events") or [])[:4],
                "top_articles": compact_news_items,
            },
            "risk_summary": {
                "overall_risk_level": risk_findings.get("overall_risk_level"),
                "risk_summary": str(risk_findings.get("risk_summary") or "")[:450],
                "top_risks": [
                    {
                        "risk_type": r.get("risk_type"),
                        "severity": r.get("severity"),
                        "confidence_status": r.get("confidence_status"),
                        "description": str(r.get("description") or "")[:180],
                    }
                    for r in (risk_findings.get("risks") or [])[:5]
                    if isinstance(r, dict)
                ],
            },
            "valuation_summary": {
                "valuation_status": valuation_findings.get("valuation_status"),
                "current_price": valuation_findings.get("current_price"),
                "dcf_intrinsic_value": valuation_findings.get("dcf_intrinsic_value"),
                "implied_upside_pct": valuation_findings.get("implied_upside_pct"),
                "bullish_scenario": str(valuation_findings.get("bullish_scenario") or "")[:350],
                "bearish_scenario": str(valuation_findings.get("bearish_scenario") or "")[:350],
            },
            "portfolio_summary": (
                {
                    "available": True,
                    "status_message": portfolio_findings.get("status_message"),
                    "total_value": portfolio_findings.get("total_value"),
                    "total_return_pct": portfolio_findings.get("total_return_pct"),
                    "sharpe_ratio": portfolio_findings.get("sharpe_ratio"),
                    "diversification_issues": (portfolio_findings.get("diversification_issues") or [])[:3],
                }
                if portfolio_findings.get("available")
                else {"available": False}
            ),
            "known_limitations": all_limitations[:8],
            "partial_report": is_partial,
        }

        try:
            structured, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=REPORT_SYSTEM_PROMPT,
                user_prompt=json.dumps(context, default=str),
                schema_cls=FinalReportOutput,
                temperature=0.25,
                max_tokens=1600,
            )
            structured.company_name = structured.company_name or company_name
            structured.ticker = clean_ticker
            structured.research_type = research_type
            structured.generated_at = timestamp
            structured.partial_report = is_partial
            structured.key_metrics_snapshot = metrics_snapshot
            if not portfolio_findings.get("available"):
                structured.portfolio_analysis = None

            # Preserve verified sources & all limitations
            existing_urls = {s.url for s in structured.sources}
            for src in all_sources:
                if src.url not in existing_urls:
                    structured.sources.append(src)
            for lim in all_limitations:
                if lim not in structured.research_limitations:
                    structured.research_limitations.append(lim)

            elapsed = time.perf_counter() - start
            return (
                structured.model_dump(),
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("ReportGeneratorAgent failed for %s: %s", clean_ticker, exc)
            all_limitations.append(f"Report synthesis LLM error ({type(exc).__name__}); partial structured fallback generated.")
            partial_report = FinalReportOutput(
                company_name=company_name,
                ticker=clean_ticker,
                research_type=research_type,
                executive_summary=(
                    f"Partial research report for {company_name} ({clean_ticker}). "
                    "Automated report narrative synthesis failed; underlying agent metrics and sources are preserved."
                ),
                company_overview=research_findings.get("business_overview") or "Unavailable",
                business_model_analysis=research_findings.get("business_model") or "Unavailable",
                financial_performance=(
                    f"Financial Health: {financial_findings.get('financial_health')} | "
                    f"Revenue Growth: {financial_findings.get('revenue_growth')}% | "
                    f"Net Margin: {financial_findings.get('profit_margin')}%"
                ),
                news_sentiment_analysis=news_findings.get("sentiment_summary") or "Unavailable",
                risk_assessment=risk_findings.get("risk_summary") or "Unavailable",
                valuation_analysis=(
                    f"Status: {valuation_findings.get('valuation_status')} | "
                    f"Current Price: {valuation_findings.get('current_price')} | "
                    f"DCF Estimate: {valuation_findings.get('dcf_intrinsic_value')}"
                ),
                portfolio_analysis=(
                    portfolio_findings.get("status_message")
                    if portfolio_findings.get("available")
                    else None
                ),
                bullish_scenario=valuation_findings.get("bullish_scenario") or "",
                bearish_scenario=valuation_findings.get("bearish_scenario") or "",
                key_findings=financial_findings.get("key_findings") or [],
                research_limitations=all_limitations,
                sources=all_sources,
                key_metrics_snapshot=metrics_snapshot,
                partial_report=True,
                generated_at=timestamp,
            ).model_dump()
            return (
                partial_report,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
