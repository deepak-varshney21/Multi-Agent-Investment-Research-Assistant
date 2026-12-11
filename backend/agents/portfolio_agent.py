"""Agent 6: Portfolio Analyst Agent — Conditional Portfolio Analytics."""

from datetime import datetime, timezone
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from backend.agents.base import make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.portfolio_schema import PortfolioAnalysisOutput
from backend.tools.portfolio_tool import PortfolioTool

logger = logging.getLogger(__name__)


class PortfolioAnalystAgent:
    """
    Agent 6: Analyzes user-supplied portfolio holdings using Python/Pandas/NumPy.
    Automatically skips if no portfolio holdings are provided.
    """

    def __init__(
        self,
        llm_manager: Optional[LLMManager] = None,
        portfolio_tool: Optional[PortfolioTool] = None,
    ):
        self.llm_manager = llm_manager
        self.portfolio_tool = portfolio_tool or PortfolioTool()

    async def run(
        self,
        *,
        portfolio_holdings: Optional[List[Dict[str, Any]]],
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()

        if not portfolio_holdings:
            output = PortfolioAnalysisOutput(
                available=False,
                status_message="Portfolio holdings not provided; portfolio analysis skipped.",
                data_timestamp=timestamp,
                limitations=["User did not submit portfolio holdings."],
            ).model_dump()
            elapsed = time.perf_counter() - start
            return (
                output,
                make_agent_meta(status="Skipped", execution_time=elapsed),
            )

        try:
            raw = await self.portfolio_tool.analyze_portfolio(portfolio_holdings)
            validated = PortfolioAnalysisOutput.model_validate(raw).model_dump()
            elapsed = time.perf_counter() - start
            status = "Completed" if validated.get("available") else "Skipped"
            return (
                validated,
                make_agent_meta(status=status, execution_time=elapsed),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.error("PortfolioAnalystAgent failed: %s", exc)
            failed = PortfolioAnalysisOutput(
                available=False,
                status_message="Portfolio analysis encountered an execution error.",
                data_timestamp=timestamp,
                limitations=[str(exc)],
            ).model_dump()
            return (
                failed,
                make_agent_meta(status="Failed", execution_time=elapsed, error=str(exc)),
            )
