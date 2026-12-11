"""
LangGraph Multi-Agent Workflow Definition.

Execution Graph:
  START -> research_agent
  research_agent -> [financial_agent, news_agent]   (Parallel Fan-Out)
  [financial_agent, news_agent] -> risk_agent       (Synchronized Barrier)
  risk_agent -> valuation_agent
  valuation_agent -> portfolio_agent (if holdings provided) | skip_portfolio (otherwise)
  portfolio_agent / skip_portfolio -> report_generator -> END
"""

from typing import Optional

from langgraph.graph import END, START, StateGraph

from backend.agents.financial_agent import FinancialAnalystAgent
from backend.agents.news_agent import NewsSentimentAgent
from backend.agents.portfolio_agent import PortfolioAnalystAgent
from backend.agents.report_agent import ReportGeneratorAgent
from backend.agents.research_agent import ResearchAgent
from backend.agents.risk_agent import RiskAnalystAgent
from backend.agents.valuation_agent import ValuationAgent
from backend.graph.nodes import ResearchGraphNodes, StatusCallback
from backend.graph.routing import route_after_valuation
from backend.graph.state import ResearchState
from backend.llm.llm_manager import LLMManager


def build_research_workflow(
    llm_manager: LLMManager,
    *,
    research_agent: Optional[ResearchAgent] = None,
    financial_agent: Optional[FinancialAnalystAgent] = None,
    news_agent: Optional[NewsSentimentAgent] = None,
    risk_agent: Optional[RiskAnalystAgent] = None,
    valuation_agent: Optional[ValuationAgent] = None,
    portfolio_agent: Optional[PortfolioAnalystAgent] = None,
    report_agent: Optional[ReportGeneratorAgent] = None,
    on_node_event: StatusCallback = None,
):
    """Compile and return the executable LangGraph multi-agent workflow."""
    nodes = ResearchGraphNodes(
        research_agent=research_agent or ResearchAgent(llm_manager=llm_manager),
        financial_agent=financial_agent or FinancialAnalystAgent(llm_manager=llm_manager),
        news_agent=news_agent or NewsSentimentAgent(llm_manager=llm_manager),
        risk_agent=risk_agent or RiskAnalystAgent(llm_manager=llm_manager),
        valuation_agent=valuation_agent or ValuationAgent(llm_manager=llm_manager),
        portfolio_agent=portfolio_agent or PortfolioAnalystAgent(llm_manager=llm_manager),
        report_agent=report_agent or ReportGeneratorAgent(llm_manager=llm_manager),
        on_node_event=on_node_event,
    )

    graph = StateGraph(ResearchState)

    graph.add_node("research_agent", nodes.research_node)
    graph.add_node("financial_agent", nodes.financial_node)
    graph.add_node("news_agent", nodes.news_node)
    graph.add_node("risk_agent", nodes.risk_node)
    graph.add_node("valuation_agent", nodes.valuation_node)
    graph.add_node("portfolio_agent", nodes.portfolio_node)
    graph.add_node("skip_portfolio", nodes.skip_portfolio_node)
    graph.add_node("report_generator", nodes.report_node)

    # 1. Research Agent runs first
    graph.add_edge(START, "research_agent")

    # 2. Parallel fan-out: Financial Analyst & News Agent run concurrently
    graph.add_edge("research_agent", "financial_agent")
    graph.add_edge("research_agent", "news_agent")

    # 3. Synchronization barrier into Risk Analyst
    graph.add_edge("financial_agent", "risk_agent")
    graph.add_edge("news_agent", "risk_agent")

    # 4. Risk -> Valuation
    graph.add_edge("risk_agent", "valuation_agent")

    # 5. Conditional Portfolio Execution
    graph.add_conditional_edges(
        "valuation_agent",
        route_after_valuation,
        {
            "portfolio_agent": "portfolio_agent",
            "skip_portfolio": "skip_portfolio",
        },
    )

    # 6. Converge into Report Generator -> END
    graph.add_edge("portfolio_agent", "report_generator")
    graph.add_edge("skip_portfolio", "report_generator")
    graph.add_edge("report_generator", END)

    return graph.compile()
