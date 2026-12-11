"""Structured Pydantic output schemas for all seven AI agents."""

from backend.schemas.research_schema import ResearchAgentOutput, SourceItem
from backend.schemas.financial_schema import FinancialAnalystOutput
from backend.schemas.news_schema import NewsArticleItem, NewsSentimentOutput
from backend.schemas.risk_schema import RiskAnalystOutput, RiskItem
from backend.schemas.valuation_schema import ValuationOutput
from backend.schemas.portfolio_schema import (
    PortfolioAnalysisOutput,
    PortfolioHoldingAnalysis,
    PortfolioHoldingInput,
)
from backend.schemas.report_schema import FinalReportOutput

__all__ = [
    "SourceItem",
    "ResearchAgentOutput",
    "FinancialAnalystOutput",
    "NewsArticleItem",
    "NewsSentimentOutput",
    "RiskItem",
    "RiskAnalystOutput",
    "ValuationOutput",
    "PortfolioHoldingInput",
    "PortfolioHoldingAnalysis",
    "PortfolioAnalysisOutput",
    "FinalReportOutput",
]
