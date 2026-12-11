"""
Research Workflow Orchestration & Database-Backed Run Management Service.

Coordinates asynchronous LangGraph execution, PostgreSQL/SQLAlchemy persistence
(Research, AgentExecution, ResearchReport), user-scoped authorization,
duplicate-job protection, and SSE live-stream subscribers.
"""

import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.db.models import AgentExecution, Research, ResearchReport
from backend.db.session import get_session_factory
from backend.graph.workflow import build_research_workflow
from backend.services.llm_service import LLMMonitoringService, get_llm_service

logger = logging.getLogger(__name__)

AGENT_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "id": "research_agent",
        "step_order": 1,
        "name": "Research Agent",
        "role": "Company Research Specialist",
        "description": "Collects company overview, business model, products, competitors, and web/IR sources via Tavily & yfinance.",
    },
    {
        "id": "financial_agent",
        "step_order": 2,
        "name": "Financial Analyst Agent",
        "role": "Professional Financial Analyst",
        "description": "Computes deterministic income, margin, ROE, ROA, leverage, and free cash flow metrics using Python & Pandas.",
    },
    {
        "id": "news_agent",
        "step_order": 3,
        "name": "News & Sentiment Agent",
        "role": "Financial News Intelligence Specialist",
        "description": "Aggregates deduplicated recent articles from NewsAPI & Tavily and classifies market-moving sentiment.",
    },
    {
        "id": "risk_agent",
        "step_order": 4,
        "name": "Risk Analyst Agent",
        "role": "Investment Risk Specialist",
        "description": "Evaluates evidence-grounded financial, market, business, competitive, regulatory, geopolitical, and valuation risks.",
    },
    {
        "id": "valuation_agent",
        "step_order": 5,
        "name": "Valuation Agent",
        "role": "Equity Valuation Specialist",
        "description": "Computes trailing multiples, 5-year unlevered DCF, WACC/growth sensitivity matrix, and peer comps in Python.",
    },
    {
        "id": "portfolio_agent",
        "step_order": 6,
        "name": "Portfolio Analyst Agent",
        "role": "Portfolio Management & Risk Specialist",
        "description": "Evaluates weights, sector concentration, annualized return, volatility, Sharpe ratio, and correlations when holdings are provided.",
    },
    {
        "id": "report_agent",
        "step_order": 7,
        "name": "Report Generator Agent",
        "role": "Senior Investment Research Report Writer",
        "description": "Synthesizes all agent outputs, highlights conflicting conclusions, and produces the final source-grounded report.",
    },
]


def _default_agent_states() -> List[Dict[str, Any]]:
    return [
        {
            **defn,
            "status": "Idle",
            "execution_time": 0.0,
            "llm_provider": None,
            "model": None,
            "fallback_used": False,
            "tokens_used": None,
            "last_activity": "Awaiting workflow dispatch",
            "error": None,
            "output": None,
        }
        for defn in AGENT_DEFINITIONS
    ]


class ResearchOrchestrationService:
    """Coordinates LangGraph research runs, durable DB persistence, and live SSE streaming."""

    def __init__(self, llm_service: Optional[LLMMonitoringService] = None):
        self.llm_service = llm_service or get_llm_service()
        self._runs: Dict[str, Dict[str, Any]] = {}
        self._run_order: List[str] = []
        self._subscribers: Dict[str, List[asyncio.Queue]] = {}
        self._tasks: Dict[str, asyncio.Task] = {}

    def _compute_progress(self, agents: List[Dict[str, Any]]) -> int:
        done_states = {"Completed", "Failed", "Skipped"}
        done = sum(1 for a in agents if a["status"] in done_states)
        return round((done / len(agents)) * 100) if agents else 0

    async def _publish_event(self, research_id: str, event_type: str, data: Dict[str, Any]) -> None:
        queues = self._subscribers.get(research_id) or []
        payload = json.dumps({"type": event_type, "data": data}, default=str)
        for q in list(queues):
            await q.put(payload)

    async def _persist_agent_update(self, research_id: str, agent_snapshot: Dict[str, Any], progress_pct: int) -> None:
        """Persist incremental agent execution status safely to the database."""
        try:
            factory = get_session_factory()
            async with factory() as session:
                row = await session.scalar(
                    select(AgentExecution).where(
                        AgentExecution.research_id == research_id,
                        AgentExecution.agent_id == agent_snapshot["id"],
                    )
                )
                now = datetime.now(timezone.utc)
                if row is not None:
                    row.status = agent_snapshot["status"]
                    row.execution_time = float(agent_snapshot.get("execution_time") or 0.0)
                    row.llm_provider = agent_snapshot.get("llm_provider")
                    row.model = agent_snapshot.get("model")
                    row.fallback_used = bool(agent_snapshot.get("fallback_used", False))
                    row.tokens_used = agent_snapshot.get("tokens_used")
                    row.last_activity = agent_snapshot.get("last_activity") or ""
                    row.error_message = agent_snapshot.get("error")
                    if agent_snapshot["status"] == "Running" and row.started_at is None:
                        row.started_at = now
                    if agent_snapshot["status"] in {"Completed", "Failed", "Skipped"}:
                        row.completed_at = now

                research_row = await session.scalar(select(Research).where(Research.id == research_id))
                if research_row is not None:
                    research_row.progress_pct = progress_pct
                await session.commit()
        except Exception as exc:
            logger.warning("Non-fatal DB telemetry update failed for %s/%s: %s", research_id, agent_snapshot["id"], type(exc).__name__)

    async def _on_node_event(self, research_id: str, agent_id: str, payload: Dict[str, Any]) -> None:
        run = self._runs.get(research_id)
        if not run:
            return

        now_iso = datetime.now(timezone.utc).isoformat()
        status = payload.get("status", "Running")
        agent_name = agent_id
        updated_agent: Optional[Dict[str, Any]] = None

        for agent in run["agents"]:
            if agent["id"] == agent_id:
                agent_name = agent["name"]
                agent["status"] = status
                if "execution_time" in payload:
                    agent["execution_time"] = payload["execution_time"]
                if payload.get("llm_provider"):
                    agent["llm_provider"] = payload["llm_provider"]
                if payload.get("model"):
                    agent["model"] = payload["model"]
                if "fallback_used" in payload:
                    agent["fallback_used"] = bool(payload["fallback_used"])
                if payload.get("tokens_used") is not None:
                    agent["tokens_used"] = payload["tokens_used"]
                if payload.get("error"):
                    agent["error"] = payload["error"]
                if payload.get("output") is not None:
                    agent["output"] = payload["output"]

                if status == "Running":
                    agent["last_activity"] = payload.get("message") or "Executing..."
                elif status == "Skipped":
                    agent["last_activity"] = "Skipped (no portfolio holdings provided)"
                elif status == "Failed":
                    agent["last_activity"] = f"Failed: {payload.get('error') or 'See error details'}"
                else:
                    agent["last_activity"] = f"Completed in {agent['execution_time']}s"
                updated_agent = dict(agent)
                break

        run["progress_pct"] = self._compute_progress(run["agents"])

        if status == "Running":
            run["logs"].append(
                {
                    "timestamp": now_iso,
                    "agent": agent_name,
                    "level": "info",
                    "message": payload.get("message") or f"{agent_name} started.",
                }
            )

        if updated_agent is not None:
            await self._persist_agent_update(research_id, updated_agent, run["progress_pct"])

        await self._publish_event(
            research_id,
            "agent_update",
            {
                "research_id": research_id,
                "agent_id": agent_id,
                "status": status,
                "progress_pct": run["progress_pct"],
                "agents": run["agents"],
                "logs": run["logs"][-15:],
            },
        )

    async def find_active_duplicate_run(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        ticker: str,
        research_type: str,
    ) -> Optional[Dict[str, Any]]:
        """Prevent accidental duplicate concurrent execution of the exact same research job."""
        clean_ticker = ticker.strip().upper()
        existing = await db.scalar(
            select(Research)
            .options(selectinload(Research.agent_executions), selectinload(Research.report))
            .where(
                Research.user_id == user_id,
                Research.ticker_symbol == clean_ticker,
                Research.research_type == research_type,
                Research.research_status.in_(["queued", "running"]),
            )
            .order_by(Research.created_at.desc())
        )
        if existing is None:
            return None
        return self._serialize_db_run(existing)

    async def create_run(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        company_name: str,
        ticker: str,
        exchange: str = "NASDAQ",
        research_type: str = "complete_analysis",
        portfolio_holdings: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        research_id = f"run-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6]}"
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        clean_ticker = ticker.strip().upper()
        holdings = portfolio_holdings or []
        initial_logs = [
            {
                "timestamp": now_iso,
                "agent": "LangGraph Supervisor",
                "level": "info",
                "message": f"Initialized research workflow {research_id} for {company_name} ({clean_ticker}).",
            }
        ]

        research_row = Research(
            id=research_id,
            user_id=user_id,
            company_name=company_name.strip(),
            ticker_symbol=clean_ticker,
            exchange=exchange.strip().upper(),
            research_type=research_type,
            research_status="running",
            progress_pct=0,
            portfolio_holdings_json=holdings,
            logs_json=initial_logs,
            created_at=now,
        )
        db.add(research_row)

        agent_states = _default_agent_states()
        for st in agent_states:
            db.add(
                AgentExecution(
                    research_id=research_id,
                    step_order=st["step_order"],
                    agent_id=st["id"],
                    agent_name=st["name"],
                    role=st["role"],
                    status="Idle",
                    execution_time=0.0,
                    last_activity=st["last_activity"],
                )
            )
        await db.commit()

        run_record = {
            "research_id": research_id,
            "user_id": user_id,
            "company_name": company_name.strip(),
            "ticker": clean_ticker,
            "exchange": exchange.strip().upper(),
            "research_type": research_type,
            "portfolio_holdings": holdings,
            "status": "running",
            "progress_pct": 0,
            "created_at": now_iso,
            "completed_at": None,
            "execution_time": None,
            "agents": agent_states,
            "logs": initial_logs,
            "research_findings": None,
            "financial_findings": None,
            "news_findings": None,
            "risk_findings": None,
            "valuation_findings": None,
            "portfolio_findings": None,
            "final_report": None,
            "errors": {},
        }
        self._runs[research_id] = run_record
        self._run_order.append(research_id)
        return run_record

    async def _persist_final_state(self, research_id: str, run: Dict[str, Any]) -> None:
        factory = get_session_factory()
        async with factory() as session:
            research_row = await session.scalar(select(Research).where(Research.id == research_id))
            if research_row is None:
                return

            research_row.research_status = run["status"]
            research_row.progress_pct = run["progress_pct"]
            research_row.completed_at = datetime.now(timezone.utc)
            research_row.execution_time = run.get("execution_time")
            research_row.error_summary = run.get("errors") or {}
            research_row.logs_json = run.get("logs") or []
            research_row.agent_outputs_json = {
                "research": run.get("research_findings"),
                "financial": run.get("financial_findings"),
                "news": run.get("news_findings"),
                "risk": run.get("risk_findings"),
                "valuation": run.get("valuation_findings"),
                "portfolio": run.get("portfolio_findings"),
            }

            if run.get("final_report"):
                report_data = run["final_report"]
                existing_rep = await session.scalar(
                    select(ResearchReport).where(ResearchReport.research_id == research_id)
                )
                if existing_rep is None:
                    session.add(
                        ResearchReport(
                            research_id=research_id,
                            report_content=report_data,
                            executive_summary=report_data.get("executive_summary") or "",
                            valuation_summary=report_data.get("valuation_analysis") or "",
                            risk_summary=report_data.get("risk_assessment") or "",
                            partial_report=bool(report_data.get("partial_report", False)),
                        )
                    )
            await session.commit()

    async def execute_run(self, research_id: str) -> Dict[str, Any]:
        run = self._runs[research_id]
        run["status"] = "running"
        started_monotonic = asyncio.get_running_loop().time()

        workflow = build_research_workflow(
            self.llm_service.manager,
            on_node_event=self._on_node_event,
        )

        initial_state = {
            "research_id": research_id,
            "company_name": run["company_name"],
            "ticker": run["ticker"],
            "research_type": run["research_type"],
            "portfolio_holdings": run["portfolio_holdings"],
            "agent_statuses": {},
            "error_info": {},
            "source_metadata": [],
            "execution_logs": [],
        }

        try:
            final_state = await workflow.ainvoke(initial_state)
            run["research_findings"] = final_state.get("research_findings")
            run["financial_findings"] = final_state.get("financial_findings")
            run["news_findings"] = final_state.get("news_findings")
            run["risk_findings"] = final_state.get("risk_findings")
            run["valuation_findings"] = final_state.get("valuation_findings")
            run["portfolio_findings"] = final_state.get("portfolio_findings")
            run["final_report"] = final_state.get("final_report")
            run["errors"] = final_state.get("error_info") or {}
            run["logs"].extend(final_state.get("execution_logs") or [])
            run["status"] = final_state.get("execution_status") or "completed"
            run["progress_pct"] = 100
            run["completed_at"] = datetime.now(timezone.utc).isoformat()
            run["execution_time"] = round(asyncio.get_running_loop().time() - started_monotonic, 2)
        except Exception as exc:
            logger.exception("Workflow execution crashed for %s", research_id)
            run["status"] = "failed"
            run["errors"]["workflow"] = "Multi-agent workflow encountered an unexpected error."
            run["completed_at"] = datetime.now(timezone.utc).isoformat()
            run["execution_time"] = round(asyncio.get_running_loop().time() - started_monotonic, 2)
            run["logs"].append(
                {
                    "timestamp": run["completed_at"],
                    "agent": "LangGraph Supervisor",
                    "level": "error",
                    "message": f"Workflow aborted: {type(exc).__name__}",
                }
            )

        try:
            await self._persist_final_state(research_id, run)
        except Exception as exc:
            logger.error("Failed persisting final research state for %s: %s", research_id, type(exc).__name__)

        await self._publish_event(
            research_id,
            "workflow_complete",
            {
                "research_id": research_id,
                "status": run["status"],
                "progress_pct": run["progress_pct"],
                "agents": run["agents"],
                "final_report": run["final_report"],
            },
        )
        return run

    async def start_background_run(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        company_name: str,
        ticker: str,
        exchange: str = "NASDAQ",
        research_type: str = "complete_analysis",
        portfolio_holdings: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[Dict[str, Any], bool]:
        duplicate = await self.find_active_duplicate_run(
            db=db,
            user_id=user_id,
            ticker=ticker,
            research_type=research_type,
        )
        if duplicate is not None:
            return duplicate, True

        run = await self.create_run(
            db=db,
            user_id=user_id,
            company_name=company_name,
            ticker=ticker,
            exchange=exchange,
            research_type=research_type,
            portfolio_holdings=portfolio_holdings,
        )
        task = asyncio.create_task(self.execute_run(run["research_id"]))
        self._tasks[run["research_id"]] = task
        return run, False

    def _serialize_db_run(self, row: Research) -> Dict[str, Any]:
        outputs = row.agent_outputs_json or {}
        agents_list = []
        if row.agent_executions:
            for ae in sorted(row.agent_executions, key=lambda x: x.step_order):
                output_key = ae.agent_id.replace("_agent", "")
                agents_list.append(
                    {
                        "id": ae.agent_id,
                        "step_order": ae.step_order,
                        "name": ae.agent_name,
                        "role": ae.role,
                        "description": next(
                            (d["description"] for d in AGENT_DEFINITIONS if d["id"] == ae.agent_id),
                            "",
                        ),
                        "status": ae.status,
                        "execution_time": ae.execution_time,
                        "llm_provider": ae.llm_provider,
                        "model": ae.model,
                        "fallback_used": ae.fallback_used,
                        "tokens_used": ae.tokens_used,
                        "last_activity": ae.last_activity,
                        "error": ae.error_message,
                        "output": outputs.get(output_key),
                    }
                )
        else:
            agents_list = _default_agent_states()

        return {
            "research_id": row.id,
            "user_id": row.user_id,
            "company_name": row.company_name,
            "ticker": row.ticker_symbol,
            "exchange": row.exchange,
            "research_type": row.research_type,
            "status": row.research_status,
            "progress_pct": row.progress_pct,
            "created_at": row.created_at.isoformat(),
            "completed_at": row.completed_at.isoformat() if row.completed_at else None,
            "execution_time": row.execution_time,
            "agents": agents_list,
            "logs": row.logs_json or [],
            "research_findings": outputs.get("research"),
            "financial_findings": outputs.get("financial"),
            "news_findings": outputs.get("news"),
            "risk_findings": outputs.get("risk"),
            "valuation_findings": outputs.get("valuation"),
            "portfolio_findings": outputs.get("portfolio"),
            "final_report": row.report.report_content if row.report else None,
            "errors": row.error_summary or {},
        }

    async def get_user_run(
        self,
        *,
        db: AsyncSession,
        research_id: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        mem = self._runs.get(research_id)
        if mem is not None:
            if mem.get("user_id") != user_id:
                return None
            return mem

        row = await db.scalar(
            select(Research)
            .options(selectinload(Research.agent_executions), selectinload(Research.report))
            .where(Research.id == research_id, Research.user_id == user_id)
        )
        if row is None:
            return None
        return self._serialize_db_run(row)

    async def list_user_history(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        research_type: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        filters = [Research.user_id == user_id]
        if search and search.strip():
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Research.company_name.ilike(term),
                    Research.ticker_symbol.ilike(term),
                    Research.id.ilike(term),
                )
            )
        if status_filter and status_filter != "ALL":
            filters.append(Research.research_status == status_filter)
        if research_type and research_type != "ALL":
            filters.append(Research.research_type == research_type)
        if date_from:
            filters.append(Research.created_at >= date_from)
        if date_to:
            filters.append(Research.created_at <= date_to)

        total = await db.scalar(select(func.count(Research.id)).where(*filters)) or 0
        offset = (page - 1) * page_size
        rows = (
            await db.scalars(
                select(Research)
                .options(selectinload(Research.report), selectinload(Research.agent_executions))
                .where(*filters)
                .order_by(Research.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )
        ).all()

        items = []
        for row in rows:
            rep = row.report.report_content if row.report else None
            total_tokens = sum(
                (ae.tokens_used or 0) for ae in (row.agent_executions or [])
            )
            items.append(
                {
                    "research_id": row.id,
                    "company_name": row.company_name,
                    "ticker": row.ticker_symbol,
                    "exchange": row.exchange,
                    "research_type": row.research_type,
                    "status": row.research_status,
                    "progress_pct": row.progress_pct,
                    "execution_time": row.execution_time,
                    "tokens_used": total_tokens,
                    "created_at": row.created_at.isoformat(),
                    "completed_at": row.completed_at.isoformat() if row.completed_at else None,
                    "executive_summary": (
                        row.report.executive_summary if row.report else ""
                    ),
                    "partial_report": (
                        row.report.partial_report if row.report else False
                    ),
                    "final_report": rep,
                }
            )
        return {
            "runs": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    async def delete_user_run(
        self,
        *,
        db: AsyncSession,
        research_id: str,
        user_id: str,
    ) -> bool:
        row = await db.scalar(
            select(Research).where(Research.id == research_id, Research.user_id == user_id)
        )
        if row is None:
            return False

        # Cancel background task if still running
        task = self._tasks.pop(research_id, None)
        if task and not task.done():
            task.cancel()

        self._runs.pop(research_id, None)
        if research_id in self._run_order:
            self._run_order.remove(research_id)

        await db.delete(row)
        await db.commit()
        return True

    async def get_agents_status(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        research_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        run: Optional[Dict[str, Any]] = None
        if research_id:
            run = await self.get_user_run(db=db, research_id=research_id, user_id=user_id)
        else:
            latest = await db.scalar(
                select(Research)
                .options(selectinload(Research.agent_executions), selectinload(Research.report))
                .where(Research.user_id == user_id)
                .order_by(Research.created_at.desc())
            )
            if latest is not None:
                mem = self._runs.get(latest.id)
                run = mem if mem is not None else self._serialize_db_run(latest)

        if not run:
            return {
                "research_id": None,
                "company_name": None,
                "ticker": None,
                "workflow_status": "idle",
                "progress_pct": 0,
                "agents": _default_agent_states(),
            }
        return {
            "research_id": run["research_id"],
            "company_name": run["company_name"],
            "ticker": run["ticker"],
            "workflow_status": run["status"],
            "progress_pct": run["progress_pct"],
            "agents": run["agents"],
        }

    async def get_agent_logs(
        self,
        *,
        db: AsyncSession,
        user_id: str,
        research_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        run = await self.get_agents_status(db=db, user_id=user_id, research_id=research_id)
        rid = run.get("research_id")
        if not rid:
            return {"research_id": None, "logs": []}
        full_run = await self.get_user_run(db=db, research_id=rid, user_id=user_id)
        return {"research_id": rid, "logs": (full_run or {}).get("logs") or []}

    async def shutdown_background_tasks(self) -> None:
        for rid, task in list(self._tasks.items()):
            if not task.done():
                task.cancel()
                logger.info("Cancelled pending research task %s during shutdown.", rid)
        self._tasks.clear()

    async def subscribe(self, research_id: str) -> AsyncGenerator[str, None]:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(research_id, []).append(queue)
        try:
            run = self._runs.get(research_id)
            if run:
                initial = json.dumps(
                    {
                        "type": "snapshot",
                        "data": {
                            "research_id": research_id,
                            "status": run["status"],
                            "progress_pct": run["progress_pct"],
                            "agents": run["agents"],
                            "logs": run["logs"],
                        },
                    },
                    default=str,
                )
                yield f"data: {initial}\n\n"

            while True:
                run = self._runs.get(research_id)
                if run and run["status"] in {"completed", "completed_with_warnings", "failed"} and queue.empty():
                    break
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            subs = self._subscribers.get(research_id, [])
            if queue in subs:
                subs.remove(queue)


_research_service: Optional[ResearchOrchestrationService] = None


def get_research_service() -> ResearchOrchestrationService:
    global _research_service
    if _research_service is None:
        _research_service = ResearchOrchestrationService()
    return _research_service


def reset_research_service(
    llm_service: Optional[LLMMonitoringService] = None,
) -> ResearchOrchestrationService:
    global _research_service
    _research_service = ResearchOrchestrationService(llm_service=llm_service)
    return _research_service
