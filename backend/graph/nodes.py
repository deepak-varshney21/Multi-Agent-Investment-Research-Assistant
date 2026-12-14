"""LangGraph Node Implementations Wrapping the Seven Specialized AI Agents."""

from datetime import datetime, timezone
import logging
from typing import Any, Awaitable, Callable, Dict, Optional

from backend.agents.financial_agent import FinancialAnalystAgent
from backend.agents.news_agent import NewsSentimentAgent
from backend.agents.portfolio_agent import PortfolioAnalystAgent
from backend.agents.report_agent import ReportGeneratorAgent
from backend.agents.research_agent import ResearchAgent
from backend.agents.risk_agent import RiskAnalystAgent
from backend.agents.valuation_agent import ValuationAgent
from backend.graph.state import ResearchState
from backend.schemas.news_schema import NewsSentimentOutput

logger = logging.getLogger(__name__)

StatusCallback = Optional[Callable[[str, str, Dict[str, Any]], Awaitable[None]]]


def _log_entry(agent_name: str, level: str, message: str) -> Dict[str, Any]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "level": level,
        "message": message,
    }


class ResearchGraphNodes:
    """Container binding initialized agents and optional live status callbacks."""

    def __init__(
        self,
        *,
        research_agent: ResearchAgent,
        financial_agent: FinancialAnalystAgent,
        news_agent: NewsSentimentAgent,
        risk_agent: RiskAnalystAgent,
        valuation_agent: ValuationAgent,
        portfolio_agent: PortfolioAnalystAgent,
        report_agent: ReportGeneratorAgent,
        on_node_event: StatusCallback = None,
    ):
        self.research_agent = research_agent
        self.financial_agent = financial_agent
        self.news_agent = news_agent
        self.risk_agent = risk_agent
        self.valuation_agent = valuation_agent
        self.portfolio_agent = portfolio_agent
        self.report_agent = report_agent
        self.on_node_event = on_node_event

    async def _emit(self, research_id: str, agent_id: str, payload: Dict[str, Any]) -> None:
        if self.on_node_event is not None and research_id:
            try:
                await self.on_node_event(research_id, agent_id, payload)
            except Exception:
                logger.debug("Ignoring telemetry callback error for %s", agent_id)

    async def research_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "research_agent", {"status": "Running", "message": "Gathering company profile & web sources..."})

        findings, company_info_raw, meta = await self.research_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
        )
        errors = {"research_agent": meta["error"]} if meta.get("error") else {}
        sources = findings.get("sources") or []
        await self._emit(rid, "research_agent", {**meta, "output": findings})

        return {
            "company_info_raw": company_info_raw,
            "research_findings": findings,
            "agent_statuses": {"research_agent": meta},
            "error_info": errors,
            "source_metadata": sources,
            "execution_logs": [
                _log_entry(
                    "Research Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (status={meta['status']}, provider={meta.get('llm_provider')}).",
                )
            ],
        }

    async def financial_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "financial_agent", {"status": "Running", "message": "Computing financial statement ratios in Python..."})

        findings, meta = await self.financial_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
        )
        errors = {"financial_agent": meta["error"]} if meta.get("error") else {}
        await self._emit(rid, "financial_agent", {**meta, "output": findings})

        return {
            "financial_findings": findings,
            "agent_statuses": {"financial_agent": meta},
            "error_info": errors,
            "execution_logs": [
                _log_entry(
                    "Financial Analyst Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (health={findings.get('financial_health')}).",
                )
            ],
        }

    async def news_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "news_agent", {"status": "Running", "message": "Collecting & classifying recent financial news..."})

        findings, meta = await self.news_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
        )
        # Validate NewsSentimentOutput schema before updating shared LangGraph state
        validated_findings = NewsSentimentOutput.model_validate(findings).model_dump()
        errors = {"news_agent": meta["error"]} if meta.get("error") else {}
        sources = validated_findings.get("sources") or []
        suspicious_cnt = int(validated_findings.get("suspicious_headlines_detected") or 0)
        analysis_status = validated_findings.get("analysis_status", "success")

        await self._emit(
            rid,
            "news_agent",
            {
                **meta,
                "analysis_status": analysis_status,
                "suspicious_headlines_detected": suspicious_cnt,
                "output": validated_findings,
            },
        )

        log_level = "error" if meta.get("error") else ("warning" if suspicious_cnt > 0 else "success")
        return {
            "news_findings": validated_findings,
            "agent_statuses": {"news_agent": meta},
            "error_info": errors,
            "source_metadata": sources,
            "execution_logs": [
                _log_entry(
                    "News & Sentiment Agent",
                    log_level,
                    (
                        f"Completed in {meta['execution_time']}s "
                        f"(sentiment={validated_findings.get('overall_sentiment')}, "
                        f"analysis_status={analysis_status}, suspicious={suspicious_cnt})."
                    ),
                )
            ],
        }

    async def risk_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "risk_agent", {"status": "Running", "message": "Synthesizing multi-pillar investment risk assessment..."})

        findings, meta = await self.risk_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
            research_findings=state.get("research_findings") or {},
            financial_findings=state.get("financial_findings") or {},
            news_findings=state.get("news_findings") or {},
        )
        errors = {"risk_agent": meta["error"]} if meta.get("error") else {}
        await self._emit(rid, "risk_agent", {**meta, "output": findings})

        return {
            "risk_findings": findings,
            "agent_statuses": {"risk_agent": meta},
            "error_info": errors,
            "execution_logs": [
                _log_entry(
                    "Risk Analyst Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (overall_risk={findings.get('overall_risk_level')}).",
                )
            ],
        }

    async def valuation_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "valuation_agent", {"status": "Running", "message": "Running DCF & relative valuation models in Python..."})

        findings, meta = await self.valuation_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
            company_info=state.get("company_info_raw"),
            financial_findings=state.get("financial_findings") or {},
            research_findings=state.get("research_findings") or {},
        )
        errors = {"valuation_agent": meta["error"]} if meta.get("error") else {}
        await self._emit(rid, "valuation_agent", {**meta, "output": findings})

        return {
            "valuation_findings": findings,
            "agent_statuses": {"valuation_agent": meta},
            "error_info": errors,
            "execution_logs": [
                _log_entry(
                    "Valuation Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (status={findings.get('valuation_status')}).",
                )
            ],
        }

    async def portfolio_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "portfolio_agent", {"status": "Running", "message": "Analyzing portfolio allocation, risk & correlations..."})

        findings, meta = await self.portfolio_agent.run(
            portfolio_holdings=state.get("portfolio_holdings") or [],
        )
        errors = {"portfolio_agent": meta["error"]} if meta.get("error") else {}
        await self._emit(rid, "portfolio_agent", {**meta, "output": findings})

        return {
            "portfolio_findings": findings,
            "agent_statuses": {"portfolio_agent": meta},
            "error_info": errors,
            "execution_logs": [
                _log_entry(
                    "Portfolio Analyst Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (status={meta['status']}).",
                )
            ],
        }

    async def skip_portfolio_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        findings, meta = await self.portfolio_agent.run(portfolio_holdings=None)
        await self._emit(rid, "portfolio_agent", {**meta, "output": findings})
        return {
            "portfolio_findings": findings,
            "agent_statuses": {"portfolio_agent": meta},
            "execution_logs": [
                _log_entry(
                    "Portfolio Analyst Agent",
                    "info",
                    "Skipped (no portfolio holdings provided by user).",
                )
            ],
        }

    async def report_node(self, state: ResearchState) -> Dict[str, Any]:
        rid = state.get("research_id", "")
        await self._emit(rid, "report_agent", {"status": "Running", "message": "Synthesizing final investment research report..."})

        report, meta = await self.report_agent.run(
            company_name=state["company_name"],
            ticker=state["ticker"],
            research_type=state.get("research_type") or "complete_analysis",
            research_findings=state.get("research_findings") or {},
            financial_findings=state.get("financial_findings") or {},
            news_findings=state.get("news_findings") or {},
            risk_findings=state.get("risk_findings") or {},
            valuation_findings=state.get("valuation_findings") or {},
            portfolio_findings=state.get("portfolio_findings") or {},
            agent_errors=state.get("error_info") or {},
        )
        errors = {"report_agent": meta["error"]} if meta.get("error") else {}
        await self._emit(rid, "report_agent", {**meta, "output": report})

        final_status = "completed_with_warnings" if (state.get("error_info") or errors) else "completed"
        return {
            "final_report": report,
            "execution_status": final_status,
            "agent_statuses": {"report_agent": meta},
            "error_info": errors,
            "execution_logs": [
                _log_entry(
                    "Report Generator Agent",
                    "error" if meta.get("error") else "success",
                    f"Completed in {meta['execution_time']}s (partial={report.get('partial_report')}).",
                )
            ],
        }
