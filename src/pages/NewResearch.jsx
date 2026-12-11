import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FilePlus2,
  Sparkles,
  CheckCircle2,
  ArrowRight,
  Bot,
  Workflow,
  Loader2,
  AlertCircle,
  Plus,
  Trash2,
  Briefcase,
} from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { useApp } from '@/context/AppContext';
import {
  RESEARCH_TYPES,
  EXCHANGES,
  QUICK_TICKER_SUGGESTIONS,
} from '@/data/mockResearch';
import { INITIAL_AGENTS } from '@/data/mockAgents';
import apiService from '@/services/api';

const RESEARCH_TYPE_TO_CODE = {
  'Complete Company Analysis': 'complete_analysis',
  'Financial Analysis': 'financial_analysis',
  'Risk Analysis': 'risk_analysis',
  'Valuation Analysis': 'valuation_analysis',
  'News & Sentiment Analysis': 'news_sentiment',
};

export default function NewResearch() {
  const navigate = useNavigate();
  const { settings, setActiveResearchId, addToast } = useApp();

  const [companyName, setCompanyName] = useState('');
  const [ticker, setTicker] = useState('');
  const [exchange, setExchange] = useState(settings.defaultExchange || 'NASDAQ');
  const [researchType, setResearchType] = useState(
    settings.defaultResearchType || 'Complete Company Analysis'
  );
  const [portfolioHoldings, setPortfolioHoldings] = useState([]);
  const [errors, setErrors] = useState({});
  const [isGenerating, setIsGenerating] = useState(false);
  const [progress, setProgress] = useState(0);
  const [activeAgentLabel, setActiveAgentLabel] = useState('');
  const [generatedReportId, setGeneratedReportId] = useState(null);
  const [backendError, setBackendError] = useState(null);

  const eventSourceRef = useRef(null);
  const pollTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      eventSourceRef.current?.close();
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  const selectedTypeObj =
    RESEARCH_TYPES.find((r) => r.label === researchType) || RESEARCH_TYPES[0];

  const handleQuickFill = (item) => {
    setCompanyName(item.company);
    setTicker(item.ticker);
    setExchange(item.exchange);
    setErrors({});
    setBackendError(null);
  };

  const handleAddHolding = () => {
    setPortfolioHoldings((prev) => [
      ...prev,
      { ticker: ticker || 'NVDA', quantity: '10', average_price: '120' },
    ]);
  };

  const handleUpdateHolding = (idx, field, val) => {
    setPortfolioHoldings((prev) =>
      prev.map((row, i) =>
        i === idx
          ? { ...row, [field]: field === 'ticker' ? val.toUpperCase() : val }
          : row
      )
    );
  };

  const handleRemoveHolding = (idx) => {
    setPortfolioHoldings((prev) => prev.filter((_, i) => i !== idx));
  };

  const validate = () => {
    const nextErrors = {};
    if (!companyName.trim() || companyName.trim().length < 2) {
      nextErrors.companyName = 'Please enter a valid company name (min 2 characters).';
    }
    const cleanTicker = ticker.trim().toUpperCase();
    if (!cleanTicker || !/^[A-Z0-9.-]{1,12}$/.test(cleanTicker)) {
      nextErrors.ticker = 'Enter a valid ticker symbol (e.g., NVDA, AAPL, BRK-B).';
    }
    if (!exchange) {
      nextErrors.exchange = 'Select a market or exchange.';
    }
    if (!researchType) {
      nextErrors.researchType = 'Select a research workflow type.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const finalizeRun = async (researchId, cleanTicker) => {
    eventSourceRef.current?.close();
    if (pollTimerRef.current) clearInterval(pollTimerRef.current);

    setGeneratedReportId(researchId);
    setProgress(100);
    setIsGenerating(false);

    addToast({
      title: `Multi-Agent Research Complete (${cleanTicker})`,
      description: `Workflow ${researchId} persisted to PostgreSQL. Report ready to inspect.`,
      variant: 'success',
    });
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!validate()) {
      addToast({
        title: 'Validation required',
        description: 'Please complete the required company and ticker fields.',
        variant: 'warning',
      });
      return;
    }

    setIsGenerating(true);
    setGeneratedReportId(null);
    setBackendError(null);
    setProgress(5);
    setActiveAgentLabel('Dispatching LangGraph 7-agent workflow...');

    const cleanTicker = ticker.trim().toUpperCase();
    const validHoldings = portfolioHoldings
      .filter((h) => h.ticker.trim() && Number(h.quantity) > 0 && Number(h.average_price) > 0)
      .map((h) => ({
        ticker: h.ticker.trim().toUpperCase(),
        quantity: Number(h.quantity),
        average_price: Number(h.average_price),
      }));

    try {
      const startResp = await apiService.startResearch({
        company_name: companyName.trim(),
        ticker: cleanTicker,
        exchange,
        research_type: RESEARCH_TYPE_TO_CODE[researchType] || 'complete_analysis',
        portfolio_holdings: validHoldings,
      });

      const rid = startResp.research_id;
      setActiveResearchId(rid);

      addToast({
        title: `LangGraph Workflow Started (${cleanTicker})`,
        description: `Tracking live multi-agent execution (${rid}).`,
        variant: 'info',
      });

      // Live SSE stream for progress + polling backup
      const es = new EventSource(apiService.getResearchStreamUrl(rid));
      eventSourceRef.current = es;

      es.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          const payload = parsed.data || {};
          if (typeof payload.progress_pct === 'number') {
            setProgress(Math.max(5, payload.progress_pct));
          }
          const running = (payload.agents || []).filter((a) => a.status === 'Running');
          if (running.length > 0) {
            setActiveAgentLabel(`Running: ${running.map((a) => a.name).join(' + ')}`);
          }
          if (
            parsed.type === 'workflow_complete' ||
            ['completed', 'completed_with_warnings', 'failed'].includes(payload.status)
          ) {
            finalizeRun(rid, cleanTicker);
          }
        } catch {
          // Ignore keep-alive or parse glitch
        }
      };

      pollTimerRef.current = setInterval(async () => {
        try {
          const st = await apiService.getResearchStatus(rid);
          setProgress(Math.max(5, st.progress_pct || 0));
          const running = (st.agents || []).filter((a) => a.status === 'Running');
          if (running.length > 0) {
            setActiveAgentLabel(`Running: ${running.map((a) => a.name).join(' + ')}`);
          }
          if (['completed', 'completed_with_warnings', 'failed'].includes(st.status)) {
            finalizeRun(rid, cleanTicker);
          }
        } catch {
          // Wait for next poll
        }
      }, 2500);
    } catch (err) {
      setIsGenerating(false);
      setBackendError(
        err.message ||
          `Unable to reach FastAPI backend at ${apiService.config.baseUrl}. Ensure uvicorn is running.`
      );
      addToast({
        title: 'Failed to Start Research Workflow',
        description: err.message,
        variant: 'error',
      });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="New Investment Research"
        description="Dispatch the 7-agent LangGraph research pipeline using live market data, SEC fundamentals, Tavily/NewsAPI intelligence, and centralized LLM fallback."
      />

      {/* Initiation Form */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <FilePlus2 className="h-4 w-4 text-emerald-400" />
              Research Mandate Configuration
            </CardTitle>
            <CardDescription>
              Specify the target security, analytical scope, and optional portfolio holdings.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {/* Quick-fill chips */}
            <div className="mb-5">
              <p className="mb-2 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                Quick-Fill Institutional Universe
              </p>
              <div className="flex flex-wrap gap-1.5">
                {QUICK_TICKER_SUGGESTIONS.map((item) => (
                  <button
                    key={item.ticker}
                    type="button"
                    disabled={isGenerating}
                    onClick={() => handleQuickFill(item)}
                    className="rounded border border-zinc-800 bg-zinc-950 px-2.5 py-1 font-mono text-[11px] text-zinc-300 transition-colors hover:border-emerald-500/40 hover:text-emerald-400 disabled:opacity-50"
                  >
                    {item.ticker}
                  </button>
                ))}
              </div>
            </div>

            <form onSubmit={handleGenerate} className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">
                    Company Name <span className="text-rose-400">*</span>
                  </label>
                  <Input
                    value={companyName}
                    onChange={(e) => {
                      setCompanyName(e.target.value);
                      if (errors.companyName) setErrors((prev) => ({ ...prev, companyName: null }));
                    }}
                    placeholder="e.g., NVIDIA Corporation"
                    disabled={isGenerating}
                  />
                  {errors.companyName && (
                    <p className="flex items-center gap-1 text-[11px] text-rose-400">
                      <AlertCircle className="h-3 w-3" /> {errors.companyName}
                    </p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">
                    Stock Ticker <span className="text-rose-400">*</span>
                  </label>
                  <Input
                    value={ticker}
                    onChange={(e) => {
                      setTicker(e.target.value.toUpperCase());
                      if (errors.ticker) setErrors((prev) => ({ ...prev, ticker: null }));
                    }}
                    placeholder="e.g., NVDA"
                    className="font-mono uppercase"
                    disabled={isGenerating}
                  />
                  {errors.ticker && (
                    <p className="flex items-center gap-1 text-[11px] text-rose-400">
                      <AlertCircle className="h-3 w-3" /> {errors.ticker}
                    </p>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">
                    Market / Exchange
                  </label>
                  <select
                    value={exchange}
                    onChange={(e) => setExchange(e.target.value)}
                    disabled={isGenerating}
                    className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-sm text-zinc-100 focus:border-emerald-500/60 focus:outline-none focus:ring-1 focus:ring-emerald-500/60"
                  >
                    {EXCHANGES.map((ex) => (
                      <option key={ex} value={ex} className="bg-zinc-900">
                        {ex}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">
                    Research Type
                  </label>
                  <select
                    value={researchType}
                    onChange={(e) => setResearchType(e.target.value)}
                    disabled={isGenerating}
                    className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-sm text-zinc-100 focus:border-emerald-500/60 focus:outline-none focus:ring-1 focus:ring-emerald-500/60"
                  >
                    {RESEARCH_TYPES.map((rt) => (
                      <option key={rt.id} value={rt.label} className="bg-zinc-900">
                        {rt.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Optional Portfolio Holdings (Conditional Agent 6) */}
              <div className="space-y-2.5 rounded-md border border-zinc-800/80 bg-zinc-950/50 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Briefcase className="h-3.5 w-3.5 text-sky-400" />
                    <span className="text-xs font-medium text-zinc-200">
                      Optional Portfolio Holdings (Enables Agent 6)
                    </span>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="h-7 px-2 text-[11px]"
                    onClick={handleAddHolding}
                    disabled={isGenerating}
                  >
                    <Plus className="h-3 w-3" /> Add Holding
                  </Button>
                </div>

                {portfolioHoldings.length === 0 ? (
                  <p className="text-[11px] text-zinc-500">
                    Leave empty to skip Portfolio Analyst Agent cleanly, or add holdings to analyze weights, sector concentration, volatility, and Sharpe ratio.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {portfolioHoldings.map((h, idx) => (
                      <div key={idx} className="grid grid-cols-12 items-center gap-2">
                        <Input
                          value={h.ticker}
                          onChange={(e) => handleUpdateHolding(idx, 'ticker', e.target.value)}
                          placeholder="Ticker"
                          className="col-span-4 h-8 font-mono text-xs uppercase"
                          disabled={isGenerating}
                        />
                        <Input
                          type="number"
                          min="0.01"
                          step="any"
                          value={h.quantity}
                          onChange={(e) => handleUpdateHolding(idx, 'quantity', e.target.value)}
                          placeholder="Qty"
                          className="col-span-3 h-8 font-mono text-xs"
                          disabled={isGenerating}
                        />
                        <Input
                          type="number"
                          min="0.01"
                          step="any"
                          value={h.average_price}
                          onChange={(e) =>
                            handleUpdateHolding(idx, 'average_price', e.target.value)
                          }
                          placeholder="Avg $"
                          className="col-span-4 h-8 font-mono text-xs"
                          disabled={isGenerating}
                        />
                        <button
                          type="button"
                          onClick={() => handleRemoveHolding(idx)}
                          disabled={isGenerating}
                          className="col-span-1 flex h-8 items-center justify-center rounded text-zinc-500 hover:bg-rose-500/10 hover:text-rose-400"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {backendError && (
                <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                  {backendError}
                </div>
              )}

              {/* Live LangGraph Execution Progress */}
              {(isGenerating || generatedReportId) && (
                <div className="space-y-3 rounded-md border border-zinc-800 bg-zinc-950/80 p-4">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-zinc-200">
                      {isGenerating
                        ? activeAgentLabel
                        : `Completed: Report ${generatedReportId} ready`}
                    </span>
                    <span className="font-mono text-emerald-400 tabular-nums">
                      {progress}%
                    </span>
                  </div>
                  <Progress value={progress} />
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <span className="text-[11px] text-zinc-400">
                      {isGenerating
                        ? 'Executing live LangGraph multi-agent pipeline...'
                        : 'Saved in session Research History'}
                    </span>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => navigate('/system/agents')}
                      >
                        Live Agent Monitor
                      </Button>
                      {generatedReportId && (
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => navigate(`/research/report/${generatedReportId}`)}
                        >
                          Open Full Report
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              )}

              <div className="pt-2">
                <Button
                  type="submit"
                  size="lg"
                  disabled={isGenerating}
                  className="w-full font-semibold tracking-wide"
                >
                  {isGenerating ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      ORCHESTRATING LANGGRAPH AGENTS...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      GENERATE RESEARCH REPORT
                    </>
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Right Preview Card */}
        <Card className="lg:col-span-5 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Analytical Scope Preview</CardTitle>
            <CardDescription>{selectedTypeObj.description}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
                <span className="text-[10px] uppercase tracking-wider text-zinc-500">
                  Orchestration Engine
                </span>
                <p className="mt-1 font-mono text-sm font-semibold text-zinc-100">
                  LangGraph DAG
                </p>
              </div>
              <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3">
                <span className="text-[10px] uppercase tracking-wider text-zinc-500">
                  LLM Fallback Chain
                </span>
                <p className="mt-1 truncate font-mono text-xs font-semibold text-emerald-400">
                  Gemini → OpenRouter → Groq
                </p>
              </div>
            </div>

            <div>
              <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                What Will Be Analyzed
              </h4>
              <ul className="space-y-2">
                {selectedTypeObj.coverage.map((point, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 rounded-md border border-zinc-800/60 bg-zinc-950/40 px-3 py-2 text-xs text-zinc-300"
                  >
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Seven AI Agents & Expected Research Workflow */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Bot className="h-4 w-4 text-emerald-400" />
              Seven Specialized AI Agents Involved
            </CardTitle>
            <CardDescription>
              Collaborative LangGraph agent roster executing across parallel and conditional stages
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {INITIAL_AGENTS.map((agent) => (
                <div
                  key={agent.id}
                  className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-semibold text-zinc-500">
                      AGENT {String(agent.stepOrder).padStart(2, '0')}
                    </span>
                    <span className="font-mono text-[10px] text-emerald-400">
                      LLMManager
                    </span>
                  </div>
                  <p className="mt-1 text-xs font-semibold text-zinc-100">{agent.name}</p>
                  <p className="mt-0.5 text-[11px] text-zinc-400">{agent.role}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Workflow className="h-4 w-4 text-sky-400" />
              LangGraph Execution Pipeline
            </CardTitle>
            <CardDescription>
              Parallel fan-out and synchronization barrier across specialist agents
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {[
              {
                stage: 'Stage 1 — Company Research',
                detail: 'Research Agent retrieves yfinance profile + Tavily web/IR sources.',
              },
              {
                stage: 'Stage 2 — Parallel Financial & News Fan-Out',
                detail:
                  'Financial Analyst (deterministic Python ratios) & News Agent (NewsAPI + Tavily) run concurrently.',
              },
              {
                stage: 'Stage 3 — Risk & Valuation',
                detail:
                  'Risk Analyst evaluates 8 risk pillars; Valuation Agent runs Python DCF & sensitivity grid.',
              },
              {
                stage: 'Stage 4 — Conditional Portfolio & Report Synthesis',
                detail:
                  'Portfolio Agent runs only if holdings provided; Report Generator produces the final dossier.',
              },
            ].map((step, index) => (
              <div
                key={step.stage}
                className="flex items-start gap-3 rounded-md border border-zinc-800/70 bg-zinc-950/50 p-3"
              >
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-zinc-700 bg-zinc-900 font-mono text-[10px] font-bold text-emerald-400">
                  {index + 1}
                </span>
                <div className="space-y-0.5">
                  <p className="text-xs font-semibold text-zinc-100">{step.stage}</p>
                  <p className="text-[11px] leading-relaxed text-zinc-400">{step.detail}</p>
                </div>
                {index < 3 && (
                  <ArrowRight className="mt-1 hidden h-3.5 w-3.5 shrink-0 text-zinc-600 sm:block" />
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
