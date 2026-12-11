"""Agent 5: Valuation Agent — Deterministic Python Valuation + LLM Scenario Commentary."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel

from backend.agents.base import invoke_structured_llm, make_agent_meta
from backend.llm.llm_manager import LLMManager
from backend.schemas.valuation_schema import ValuationOutput
from backend.tools.company_info_tool import CompanyInfoTool
from backend.tools.valuation_tool import ValuationTool

logger = logging.getLogger(__name__)

VALUATION_SYSTEM_PROMPT = """You are an Institutional Equity Valuation Specialist.
All multiples (P/E, P/B, EV/EBITDA), DCF intrinsic value, and sensitivity matrices have ALREADY been calculated in Python.
Responsibilities:
1. Write a grounded bullish_scenario explaining what operating/multiple drivers could justify upside relative to current price and sensitivity range.
2. Write a grounded bearish_scenario explaining key downside valuation sensitivities (WACC expansion, FCF deceleration, multiple compression).
Strict Rules:
- NEVER alter, invent, or recalculate stock prices, DCF figures, or multiples.
- NEVER present intrinsic value estimates as guaranteed future stock prices."""


class _ValuationScenarios(BaseModel):
    bullish_scenario: str = ""
    bearish_scenario: str = ""


class ValuationAgent:
    """Agent 5: Computes multiples and DCF valuation in Python and frames bull/bear scenarios."""

    def __init__(
        self,
        llm_manager: LLMManager,
        valuation_tool: Optional[ValuationTool] = None,
        company_info_tool: Optional[CompanyInfoTool] = None,
    ):
        self.llm_manager = llm_manager
        self.valuation_tool = valuation_tool or ValuationTool()
        self.company_info_tool = company_info_tool or CompanyInfoTool()

    async def run(
        self,
        *,
        company_name: str,
        ticker: str,
        company_info: Optional[Dict[str, Any]],
        financial_findings: Dict[str, Any],
        research_findings: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        start = time.perf_counter()
        clean_ticker = ticker.strip().upper()
        timestamp = datetime.now(timezone.utc).isoformat()

        resolved_info = company_info
        if not resolved_info:
            resolved_info = await self.company_info_tool.get_company_info(clean_ticker)

        # Extract candidate peer tickers if Research Agent mentioned ticker symbols in parentheses
        competitors = research_findings.get("competitors") or []
        peer_tickers: List[str] = []
        for comp in competitors:
            if isinstance(comp, str):
                tokens = [t.strip("(),.") for t in comp.split()]
                for tok in tokens:
                    if tok.isupper() and 1 <= len(tok) <= 5 and tok.isalpha() and tok != clean_ticker:
                        peer_tickers.append(tok)

        val_data = await self.valuation_tool.run_valuation(
            company_info=resolved_info,
            financial_metrics=financial_findings,
            peer_tickers=peer_tickers,
        )

        if val_data.get("valuation_status") == "Unavailable" and val_data.get("current_price") is None:
            elapsed = time.perf_counter() - start
            output = ValuationOutput(
                **val_data,
                bullish_scenario="Bullish valuation scenario unavailable due to missing market/FCF inputs.",
                bearish_scenario="Bearish valuation scenario unavailable due to missing market/FCF inputs.",
            ).model_dump()
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed),
            )

        llm_input = {
            "company_name": company_name,
            "ticker": clean_ticker,
            "valuation_metrics": val_data,
        }

        try:
            scenarios, llm_meta = await invoke_structured_llm(
                llm_manager=self.llm_manager,
                system_prompt=VALUATION_SYSTEM_PROMPT,
                user_prompt=json.dumps(llm_input, default=str),
                schema_cls=_ValuationScenarios,
                temperature=0.2,
                max_tokens=900,
            )
            output = ValuationOutput(
                **val_data,
                bullish_scenario=scenarios.bullish_scenario,
                bearish_scenario=scenarios.bearish_scenario,
            ).model_dump()
            elapsed = time.perf_counter() - start
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed, llm_meta=llm_meta),
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.warning("ValuationAgent LLM scenario step failed (%s); preserving computed valuation.", exc)
            val_data["limitations"] = list(val_data.get("limitations") or []) + [
                f"LLM valuation scenario narrative failed ({type(exc).__name__}); quantitative model preserved."
            ]
            output = ValuationOutput(
                **val_data,
                bullish_scenario="DCF model estimate supports upside if FCF growth meets or exceeds base assumptions.",
                bearish_scenario="Multiple compression or higher discount rates could reduce implied intrinsic value.",
            ).model_dump()
            return (
                output,
                make_agent_meta(status="Completed", execution_time=elapsed, error=str(exc)),
            )
