"""Comprehensive Unit & Integration Tests for Phase 3 Agents, Tools, and LangGraph Workflow."""

import asyncio
import json
import time
from typing import Any, Dict, List

import pytest

from backend.agents.financial_agent import FinancialAnalystAgent
from backend.agents.news_agent import NewsSentimentAgent
from backend.agents.portfolio_agent import PortfolioAnalystAgent
from backend.agents.report_agent import ReportGeneratorAgent
from backend.agents.research_agent import ResearchAgent
from backend.agents.risk_agent import RiskAnalystAgent
from backend.agents.valuation_agent import ValuationAgent
from backend.graph.workflow import build_research_workflow
from backend.llm.exceptions import LLMProviderUnavailableError
from backend.llm.llm_manager import LLMManager
from backend.llm.providers.base import ProviderGenerationResult, TokenUsage
from backend.services.llm_service import LLMMonitoringService
from backend.tests.conftest import MockLLMProvider
from backend.tools.financial_metrics import compute_financial_metrics
from backend.tools.news_tool import _is_duplicate_article
from backend.tools.valuation_tool import ValuationTool


def _nvda_company_info() -> Dict[str, Any]:
    return {
        "is_valid": True,
        "ticker": "NVDA",
        "company_name": "NVIDIA Corporation",
        "sector": "Technology",
        "industry": "Semiconductors",
        "country": "United States",
        "website": "https://www.nvidia.com",
        "currency": "USD",
        "financial_currency": "USD",
        "business_summary": "NVIDIA designs GPUs and accelerated computing platforms for AI and data centers.",
        "employees": 29600,
        "current_price": 140.0,
        "market_cap": 3430000000000.0,
        "shares_outstanding": 24500000000.0,
        "trailing_pe": 48.0,
        "price_to_book": 42.5,
        "enterprise_to_ebitda": 40.2,
        "beta": 1.65,
        "total_debt": 10000000000.0,
        "total_cash": 38000000000.0,
        "source_url": "https://finance.yahoo.com/quote/NVDA",
        "timestamp": "2026-12-10T10:00:00+00:00",
        "error": None,
    }


def _nvda_statements() -> Dict[str, Any]:
    return {
        "ticker": "NVDA",
        "company_name": "NVIDIA Corporation",
        "currency": "USD",
        "data_available": True,
        "timestamp": "2026-12-10T10:00:00+00:00",
        "limitations": [],
        "annual": {
            "income_statement": {
                "Total Revenue": {"2024-01-31": 60922000000.0, "2025-01-31": 130497000000.0},
                "Net Income": {"2024-01-31": 29760000000.0, "2025-01-31": 72880000000.0},
                "Diluted EPS": {"2024-01-31": 1.19, "2025-01-31": 2.94},
            },
            "balance_sheet": {
                "Stockholders Equity": {"2024-01-31": 42978000000.0, "2025-01-31": 79327000000.0},
                "Total Assets": {"2024-01-31": 65728000000.0, "2025-01-31": 111601000000.0},
                "Total Debt": {"2024-01-31": 11056000000.0, "2025-01-31": 10270000000.0},
                "Cash And Cash Equivalents": {"2024-01-31": 25984000000.0, "2025-01-31": 38400000000.0},
            },
            "cash_flow": {
                "Operating Cash Flow": {"2024-01-31": 28090000000.0, "2025-01-31": 64089000000.0},
                "Capital Expenditure": {"2024-01-31": -1069000000.0, "2025-01-31": -3236000000.0},
                "Free Cash Flow": {"2024-01-31": 27021000000.0, "2025-01-31": 60853000000.0},
            },
        },
        "quarterly": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
    }


def _smart_mock_llm_behavior(_call_num: int, prompt: str, _temp: float, _max_tok: int):
    """Return valid schema-compliant JSON matched to whichever agent invoked the LLM."""
    if '"title": "ResearchAgentOutput"' in prompt:
        content = json.dumps(
            {
                "company_name": "NVIDIA Corporation",
                "ticker": "NVDA",
                "business_overview": "NVIDIA leads accelerated computing and AI data center GPUs.",
                "business_model": "Fabless semiconductor designer paired with CUDA full-stack software.",
                "products": ["Blackwell GPUs", "CUDA Platform", "NVLink Networking"],
                "revenue_segments": ["Data Center", "Gaming", "Professional Visualization"],
                "industry": "Semiconductors",
                "competitors": ["AMD", "Intel (INTC)", "Broadcom (AVGO)"],
                "competitive_advantages": ["CUDA ecosystem lock-in", "Full-stack AI hardware-software"],
                "growth_opportunities": ["Sovereign AI infrastructure", "Enterprise AI inference"],
                "recent_developments": ["Blackwell architecture scaling across cloud hyperscalers"],
                "sources": [
                    {
                        "title": "NVIDIA Official Overview",
                        "url": "https://www.nvidia.com",
                        "source_type": "web_search",
                        "published_at": "2026-12-01",
                    }
                ],
                "data_timestamp": "2026-12-10T10:00:00Z",
                "limitations": [],
            }
        )
    elif '"title": "_FinancialNarrativeOutput"' in prompt:
        content = json.dumps(
            {
                "key_findings": [
                    "Revenue grew 114.2% YoY to $130.5B with 55.85% net profit margin.",
                    "ROE reached 119.18% with conservative Debt-to-Equity of 0.129x.",
                ]
            }
        )
    elif '"title": "NewsSentimentOutput"' in prompt:
        content = json.dumps(
            {
                "overall_sentiment": "Positive",
                "positive_news": [
                    {
                        "headline": "NVIDIA Blackwell ramp accelerates cloud AI deployments",
                        "source": "Financial Wire",
                        "publication_date": "2026-12-09T14:00:00Z",
                        "url": "https://example.com/nvda-blackwell",
                        "sentiment": "Positive",
                        "summary": "Cloud providers expand Blackwell rack deployments.",
                        "potential_impact": "Supports near-term data center demand visibility.",
                    }
                ],
                "negative_news": [],
                "neutral_news": [],
                "important_events": ["Q4 cloud AI capacity expansion"],
                "sentiment_summary": "News flow is broadly constructive around data center demand.",
                "sources": [
                    {
                        "title": "NVIDIA Blackwell ramp accelerates cloud AI deployments",
                        "url": "https://example.com/nvda-blackwell",
                        "source_type": "news",
                        "published_at": "2026-12-09T14:00:00Z",
                    }
                ],
                "data_timestamp": "2026-12-10T10:00:00Z",
                "limitations": [],
            }
        )
    elif '"title": "RiskAnalystOutput"' in prompt:
        content = json.dumps(
            {
                "overall_risk_level": "Medium",
                "risk_summary": "Strong balance sheet offsets elevated geopolitical and customer concentration risks.",
                "risks": [
                    {
                        "risk_type": "Geopolitical Risk",
                        "severity": "High",
                        "confidence_status": "confirmed",
                        "description": "Export licensing restrictions and Taiwan foundry concentration.",
                        "evidence": ["Supply concentration in Taiwan semiconductor fabs"],
                        "potential_impact": "Could constrain regional data center shipments.",
                        "source": ["https://finance.yahoo.com/quote/NVDA"],
                    }
                ],
                "uncertainties": ["Hyperscaler CapEx pacing in 2027"],
                "data_timestamp": "2026-12-10T10:00:00Z",
                "limitations": [],
            }
        )
    elif '"title": "_ValuationScenarios"' in prompt:
        content = json.dumps(
            {
                "bullish_scenario": "Sustained sovereign AI demand supports DCF upside if FCF margins hold.",
                "bearish_scenario": "CapEx moderation or higher discount rates could compress multiples.",
            }
        )
    else:
        content = json.dumps(
            {
                "company_name": "NVIDIA Corporation",
                "ticker": "NVDA",
                "research_type": "complete_analysis",
                "executive_summary": "NVIDIA exhibits strong financial growth alongside manageable leverage and high geopolitical concentration.",
                "company_overview": "NVIDIA designs accelerated GPUs and networking platforms.",
                "business_model_analysis": "Fabless silicon paired with CUDA software ecosystem.",
                "financial_performance": "Revenue grew 114.2% YoY with 55.85% net margin and $60.85B FCF.",
                "news_sentiment_analysis": "Recent news highlights strong Blackwell hyperscaler adoption.",
                "risk_assessment": "Key risk centers on export controls and foundry concentration.",
                "valuation_analysis": "DCF intrinsic value model computed with sensitivity grid.",
                "portfolio_analysis": None,
                "bullish_scenario": "Continued AI infrastructure spending drives upside.",
                "bearish_scenario": "Hyperscaler spending pause compresses valuation multiples.",
                "key_findings": ["114.2% YoY revenue growth", "Low leverage at 0.129x D/E"],
                "conflicting_conclusions": ["Strong fundamental momentum vs. elevated trailing P/E multiple"],
                "research_limitations": [],
                "sources": [],
                "partial_report": False,
                "generated_at": "2026-12-10T10:00:00Z",
            }
        )

    return ProviderGenerationResult(
        content=content,
        provider="gemini",
        model="gemini-2.5-flash",
        usage=TokenUsage(input_tokens=100, output_tokens=120, total_tokens=220),
    )


class StubSearchTool:
    async def search(self, *_args, **_kwargs):
        return {
            "results": [
                {
                    "title": "NVIDIA Data Center Overview",
                    "url": "https://example.com/nvda-overview",
                    "content": "NVIDIA leads AI GPUs and CUDA software.",
                    "published_date": "2026-12-08",
                }
            ],
            "error": None,
        }

    async def search_company_website(self, *_args, **_kwargs):
        return {"results": [], "error": None}


class StubCompanyInfoTool:
    def __init__(self, payload: Dict[str, Any]):
        self.payload = payload

    async def get_company_info(self, _ticker: str):
        return self.payload


class StubFinancialDataTool:
    def __init__(self, payload: Dict[str, Any]):
        self.payload = payload

    async def get_financial_statements(self, _ticker: str):
        return self.payload


class StubNewsTool:
    def __init__(self, articles: List[Dict[str, Any]], limitations: List[str] = None):
        self.articles = articles
        self.limitations = limitations or []

    async def fetch_company_news(self, *_args, **_kwargs):
        return {
            "articles": self.articles,
            "timestamp": "2026-12-10T10:00:00Z",
            "limitations": self.limitations,
        }


class StubValuationTool(ValuationTool):
    async def run_valuation(self, *, company_info, financial_metrics, peer_tickers=None):
        return await super().run_valuation(
            company_info=company_info,
            financial_metrics=financial_metrics,
            peer_tickers=[],  # avoid live yfinance peer calls in unit tests
        )


class StubPortfolioTool:
    async def analyze_portfolio(self, holdings):
        if not holdings:
            return {"available": False, "status_message": "Skipped", "holdings": [], "limitations": []}
        return {
            "available": True,
            "status_message": "Analyzed mocked portfolio",
            "total_value": 2300.0,
            "total_cost_basis": 2100.0,
            "total_return_pct": 9.52,
            "asset_allocation": {"NVDA": 60.87, "AAPL": 39.13},
            "sector_concentration": {"Technology": 100.0},
            "annualized_return_pct": 24.5,
            "annualized_volatility_pct": 28.1,
            "sharpe_ratio": 0.72,
            "correlation_matrix": {"NVDA": {"NVDA": 1.0, "AAPL": 0.62}, "AAPL": {"NVDA": 0.62, "AAPL": 1.0}},
            "diversification_issues": ["Zero cross-sector diversification"],
            "concentration_risks": ["Single-stock concentration: NVDA > 25%"],
            "holdings": [],
            "data_timestamp": "2026-12-10T10:00:00Z",
            "limitations": [],
        }


def test_financial_metrics_deterministic_calculations_and_edge_cases():
    metrics = compute_financial_metrics(_nvda_statements())
    assert metrics["revenue_growth"] == pytest.approx(114.2, abs=0.1)
    assert metrics["profit_margin"] == pytest.approx(55.85, abs=0.05)
    # ROE = 72.88B / ((42.978B + 79.327B) / 2) * 100 = 119.18%
    assert metrics["roe"] == pytest.approx(119.18, abs=0.1)
    # Debt-to-Equity = 10.27B / 79.327B = 0.129
    assert metrics["debt_to_equity"] == pytest.approx(0.129, abs=0.005)
    assert metrics["financial_health"] == "Strong"

    # Missing & negative financial data handling (must NOT fabricate zeros)
    missing_payload = {
        "currency": "USD",
        "annual": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
        "quarterly": {"income_statement": {}, "balance_sheet": {}, "cash_flow": {}},
        "limitations": [],
    }
    empty_metrics = compute_financial_metrics(missing_payload)
    assert empty_metrics["revenue_growth"] is None
    assert empty_metrics["profit_margin"] is None
    assert empty_metrics["roe"] is None
    assert empty_metrics["debt_to_equity"] is None
    assert empty_metrics["financial_health"] == "Insufficient Data"


def test_news_deduplication_helper():
    existing = [{"headline": "NVIDIA announces Blackwell GPU production ramp", "url": "https://a.com/news?id=1"}]
    assert _is_duplicate_article({"headline": "Different title", "url": "https://a.com/news?id=99"}, existing)
    assert _is_duplicate_article({"headline": "NVIDIA announces Blackwell GPU production ramp!", "url": "https://b.com/other"}, existing)
    assert not _is_duplicate_article({"headline": "AMD releases quarterly guidance", "url": "https://b.com/amd"}, existing)


@pytest.mark.asyncio
async def test_invalid_ticker_handled_gracefully(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    llm_mgr = LLMManager(
        settings=test_settings,
        providers=[
            MockLLMProvider(
                name="gemini",
                display_name="Google Gemini",
                priority=1,
                role="Primary",
                model="gemini-2.5-flash",
                behavior=_smart_mock_llm_behavior,
            )
        ],
        monitoring_service=service,
    )

    class EmptySearch:
        async def search(self, *_a, **_kw):
            return {"results": [], "error": None}

        async def search_company_website(self, *_a, **_kw):
            return {"results": [], "error": None}

    research_agent = ResearchAgent(
        llm_manager=llm_mgr,
        search_tool=EmptySearch(),
        company_info_tool=StubCompanyInfoTool({"is_valid": False, "ticker": "INVALID999", "error": "Ticker not found"}),
    )
    output, _raw, meta = await research_agent.run(company_name="Invalid Co", ticker="INVALID999")
    assert meta["status"] == "Failed"
    assert "not found" in (meta["error"] or "").lower()
    assert output["ticker"] == "INVALID999"


@pytest.mark.asyncio
async def test_langgraph_full_workflow_parallel_execution_and_conditional_portfolio(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    # Also test Phase 2 fallback inside Phase 3 LangGraph workflow:
    # Gemini fails -> OpenRouter succeeds!
    gemini = MockLLMProvider(
        name="gemini",
        display_name="Google Gemini",
        priority=1,
        role="Primary",
        model="gemini-2.5-flash",
        behavior=LLMProviderUnavailableError("503", provider="gemini"),
    )
    openrouter = MockLLMProvider(
        name="openrouter",
        display_name="OpenRouter",
        priority=2,
        role="First Fallback",
        model="openrouter-model",
        behavior=_smart_mock_llm_behavior,
    )
    llm_mgr = LLMManager(settings=test_settings, providers=[gemini, openrouter], monitoring_service=service)

    # Track execution windows of financial_agent and news_agent to prove parallel execution
    windows: Dict[str, tuple[float, float]] = {}

    class TimedFinancialAgent(FinancialAnalystAgent):
        async def run(self, **kwargs):
            t0 = time.perf_counter()
            await asyncio.sleep(0.08)
            res = await super().run(**kwargs)
            windows["financial"] = (t0, time.perf_counter())
            return res

    class TimedNewsAgent(NewsSentimentAgent):
        async def run(self, **kwargs):
            t0 = time.perf_counter()
            await asyncio.sleep(0.08)
            res = await super().run(**kwargs)
            windows["news"] = (t0, time.perf_counter())
            return res

    articles = [
        {
            "headline": "NVIDIA Blackwell ramp accelerates cloud AI deployments",
            "source": "Financial Wire",
            "publication_date": "2026-12-09T14:00:00Z",
            "url": "https://example.com/nvda-blackwell",
            "snippet": "Cloud providers expand Blackwell deployments.",
        }
    ]

    workflow = build_research_workflow(
        llm_mgr,
        research_agent=ResearchAgent(
            llm_manager=llm_mgr,
            search_tool=StubSearchTool(),
            company_info_tool=StubCompanyInfoTool(_nvda_company_info()),
        ),
        financial_agent=TimedFinancialAgent(
            llm_manager=llm_mgr,
            financial_data_tool=StubFinancialDataTool(_nvda_statements()),
        ),
        news_agent=TimedNewsAgent(
            llm_manager=llm_mgr,
            news_tool=StubNewsTool(articles),
        ),
        risk_agent=RiskAnalystAgent(llm_manager=llm_mgr),
        valuation_agent=ValuationAgent(
            llm_manager=llm_mgr,
            valuation_tool=StubValuationTool(),
            company_info_tool=StubCompanyInfoTool(_nvda_company_info()),
        ),
        portfolio_agent=PortfolioAnalystAgent(
            llm_manager=llm_mgr,
            portfolio_tool=StubPortfolioTool(),
        ),
        report_agent=ReportGeneratorAgent(llm_manager=llm_mgr),
    )

    # Run 1: Without portfolio holdings -> Portfolio Agent should be Skipped
    state_no_port = await workflow.ainvoke(
        {
            "research_id": "test-run-1",
            "company_name": "NVIDIA Corporation",
            "ticker": "NVDA",
            "research_type": "complete_analysis",
            "portfolio_holdings": [],
            "agent_statuses": {},
            "error_info": {},
            "source_metadata": [],
            "execution_logs": [],
        }
    )

    assert state_no_port["execution_status"] == "completed"
    assert state_no_port["agent_statuses"]["portfolio_agent"]["status"] == "Skipped"
    assert state_no_port["portfolio_findings"]["available"] is False
    assert state_no_port["valuation_findings"]["dcf_intrinsic_value"] is not None
    assert state_no_port["valuation_findings"]["sensitivity_analysis"]["intrinsic_value_grid"]
    assert len(state_no_port["final_report"]["sources"]) >= 2
    assert service.fallback_count >= 1  # Proven Gemini -> OpenRouter fallback during workflow!

    # Verify Financial & News overlapped in time (parallel execution)
    f_start, f_end = windows["financial"]
    n_start, n_end = windows["news"]
    assert max(f_start, n_start) < min(f_end, n_end)

    # Run 2: With portfolio holdings -> Portfolio Agent executes and completes!
    state_with_port = await workflow.ainvoke(
        {
            "research_id": "test-run-2",
            "company_name": "NVIDIA Corporation",
            "ticker": "NVDA",
            "research_type": "complete_analysis",
            "portfolio_holdings": [{"ticker": "NVDA", "quantity": 10, "average_price": 120}],
            "agent_statuses": {},
            "error_info": {},
            "source_metadata": [],
            "execution_logs": [],
        }
    )
    assert state_with_port["agent_statuses"]["portfolio_agent"]["status"] == "Completed"
    assert state_with_port["portfolio_findings"]["available"] is True
    assert state_with_port["portfolio_findings"]["total_value"] == 2300.0


@pytest.mark.asyncio
async def test_partial_report_preserved_when_news_agent_rate_limited(test_settings):
    service = LLMMonitoringService(settings=test_settings)
    llm_mgr = LLMManager(
        settings=test_settings,
        providers=[
            MockLLMProvider(
                name="gemini",
                display_name="Google Gemini",
                priority=1,
                role="Primary",
                model="gemini-2.5-flash",
                behavior=_smart_mock_llm_behavior,
            )
        ],
        monitoring_service=service,
    )

    workflow = build_research_workflow(
        llm_mgr,
        research_agent=ResearchAgent(
            llm_manager=llm_mgr,
            search_tool=StubSearchTool(),
            company_info_tool=StubCompanyInfoTool(_nvda_company_info()),
        ),
        financial_agent=FinancialAnalystAgent(
            llm_manager=llm_mgr,
            financial_data_tool=StubFinancialDataTool(_nvda_statements()),
        ),
        news_agent=NewsSentimentAgent(
            llm_manager=llm_mgr,
            news_tool=StubNewsTool([], limitations=["NewsAPI rate limit exceeded (HTTP 429)."]),
        ),
        risk_agent=RiskAnalystAgent(llm_manager=llm_mgr),
        valuation_agent=ValuationAgent(
            llm_manager=llm_mgr,
            valuation_tool=StubValuationTool(),
            company_info_tool=StubCompanyInfoTool(_nvda_company_info()),
        ),
        portfolio_agent=PortfolioAnalystAgent(
            llm_manager=llm_mgr,
            portfolio_tool=StubPortfolioTool(),
        ),
        report_agent=ReportGeneratorAgent(llm_manager=llm_mgr),
    )

    result = await workflow.ainvoke(
        {
            "research_id": "test-run-partial",
            "company_name": "NVIDIA Corporation",
            "ticker": "NVDA",
            "research_type": "complete_analysis",
            "portfolio_holdings": [],
            "agent_statuses": {},
            "error_info": {},
            "source_metadata": [],
            "execution_logs": [],
        }
    )

    assert "NewsAPI rate limit exceeded" in " ".join(result["final_report"]["research_limitations"])
    assert result["financial_findings"]["revenue_growth"] is not None
