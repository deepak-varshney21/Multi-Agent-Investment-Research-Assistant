import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Printer,
  AlertTriangle,
  ExternalLink,
  CheckCircle2,
  ShieldAlert,
  TrendingUp,
  TrendingDown,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { ChartCard } from '@/components/common/ChartCard';
import { ChartTooltip } from '@/components/common/ChartTooltip';
import { StatusBadge } from '@/components/common/StatusBadge';
import { LoadingState } from '@/components/common/LoadingState';
import { EmptyState } from '@/components/common/EmptyState';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { formatCurrency, formatPercent } from '@/utils/formatters';
import apiService from '@/services/api';

export default function ResearchReport() {
  const { researchId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiService
      .getResearchReport(researchId)
      .then((res) => {
        if (active) {
          setData(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load research report.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [researchId]);

  if (loading) {
    return <LoadingState label={`Loading research report ${researchId}...`} rows={6} />;
  }

  if (error || !data?.report) {
    return (
      <EmptyState
        title="Research Report Not Available"
        description={error || 'The requested research report has not finished or does not exist.'}
        action={
          <Button size="sm" onClick={() => navigate('/research/history')}>
            Back to Research History
          </Button>
        }
      />
    );
  }

  const report = data.report;
  const agents = data.agent_outputs || {};
  const financial = agents.financial || {};
  const valuation = agents.valuation || {};
  const risk = agents.risk || {};
  const news = agents.news || {};
  const errors = data.errors || {};
  const portfolio = agents.portfolio || {};
  const metrics = report.key_metrics_snapshot || {};

  const newsArticles = [
    ...(news.positive_news || []),
    ...(news.negative_news || []),
    ...(news.neutral_news || []),
  ];
  const preservedHeadlines = news.preserved_headlines || [];
  const hasNewsError = news.analysis_status === 'failed' || Boolean(errors.news_agent);
  const hasSuspiciousNews =
    news.analysis_status === 'security_warning' ||
    (news.suspicious_headlines_detected || 0) > 0 ||
    (news.security_warnings?.length || 0) > 0;
  const isPartialNews =
    news.analysis_status === 'partial' || news.analysis_status === 'unavailable';

  const newsState = hasNewsError
    ? {
        badge: 'Failure',
        message: 'News analysis could not be completed.',
        agentBadge: 'Failed',
        agentNote: 'News Agent processing encountered an error.',
      }
    : hasSuspiciousNews
    ? {
        badge: 'Security Warning',
        message: 'Suspicious content was treated as untrusted data.',
        agentBadge: 'Completed',
        agentNote: 'News Agent processing finished.',
      }
    : isPartialNews
    ? {
        badge: 'Partial',
        message: 'Some news data was unavailable.',
        agentBadge: 'Completed',
        agentNote: 'News Agent processing finished.',
      }
    : {
        badge: 'Success',
        message: 'News analysis completed.',
        agentBadge: 'Completed',
        agentNote: 'News Agent processing finished.',
      };

  // Build Revenue & Net Income chart data from Financial Analyst Agent
  const revMap = financial.revenue || {};
  const niMap = financial.net_income || {};
  const periods = Array.from(new Set([...Object.keys(revMap), ...Object.keys(niMap)])).sort();
  const financialChartData = periods.map((p) => ({
    period: p,
    revenueB: revMap[p] != null ? Number((revMap[p] / 1e9).toFixed(2)) : null,
    netIncomeB: niMap[p] != null ? Number((niMap[p] / 1e9).toFixed(2)) : null,
  }));

  return (
    <div className="space-y-6 print:bg-white print:text-black">
      <PageHeader
        title={`${report.company_name} (${report.ticker}) — Investment Research Report`}
        description={`Generated ${report.generated_at} • Workflow ID: ${data.research_id}`}
        badge={
          <div className="flex items-center gap-2">
            <StatusBadge status={report.partial_report ? 'standby' : 'completed'} />
            {report.partial_report && (
              <span className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] text-amber-300">
                PARTIAL REPORT
              </span>
            )}
          </div>
        }
        actions={
          <div className="flex items-center gap-2 print:hidden">
            <Button variant="outline" size="sm" onClick={() => navigate('/research/history')}>
              <ArrowLeft className="h-3.5 w-3.5" />
              History
            </Button>
            <Button size="sm" onClick={() => window.print()}>
              <Printer className="h-3.5 w-3.5" />
              Export PDF / Print
            </Button>
          </div>
        }
      />

      {/* Key Metrics Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Current Price"
          value={
            metrics.current_price != null
              ? formatCurrency(metrics.current_price, { currency: metrics.currency || 'USD' })
              : 'Unavailable'
          }
          delta={metrics.pe_ratio != null ? `P/E ${metrics.pe_ratio}x` : 'No P/E'}
          trend="neutral"
          subtext={valuation.valuation_status || 'Market quote'}
        />
        <StatCard
          label="DCF Model Estimate"
          value={
            metrics.dcf_intrinsic_value != null
              ? formatCurrency(metrics.dcf_intrinsic_value, { currency: metrics.currency || 'USD' })
              : 'Unavailable'
          }
          delta={
            metrics.implied_upside_pct != null
              ? formatPercent(metrics.implied_upside_pct)
              : 'Model Estimate'
          }
          trend={
            metrics.implied_upside_pct == null
              ? 'neutral'
              : metrics.implied_upside_pct >= 0
              ? 'up'
              : 'down'
          }
          subtext="Not a guaranteed future price"
        />
        <StatCard
          label="Financial Health"
          value={metrics.financial_health || 'N/A'}
          delta={
            metrics.profit_margin_pct != null
              ? `Margin ${metrics.profit_margin_pct}%`
              : 'Margin N/A'
          }
          trend="neutral"
          subtext={
            metrics.roe_pct != null ? `ROE ${metrics.roe_pct}%` : 'ROE unavailable'
          }
        />
        <StatCard
          label="Sentiment & Risk"
          value={`${metrics.overall_sentiment || 'Neutral'} / ${metrics.overall_risk_level || 'Medium'}`}
          delta={
            metrics.debt_to_equity != null
              ? `D/E ${metrics.debt_to_equity}x`
              : 'D/E N/A'
          }
          trend="neutral"
          subtext="News sentiment / Risk level"
        />
      </div>

      {/* Executive Summary & Company / Business Model */}
      <Card className="border-zinc-800/90 bg-[#111115]">
        <CardHeader>
          <CardTitle>Executive Summary</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 text-sm leading-relaxed text-zinc-200">
          <p>{report.executive_summary}</p>
          <div className="grid grid-cols-1 gap-4 pt-2 md:grid-cols-2">
            <div className="rounded-md border border-zinc-800 bg-zinc-950/60 p-4">
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Company Overview
              </h4>
              <p className="text-xs leading-relaxed text-zinc-300">{report.company_overview}</p>
            </div>
            <div className="rounded-md border border-zinc-800 bg-zinc-950/60 p-4">
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Business Model Analysis
              </h4>
              <p className="text-xs leading-relaxed text-zinc-300">
                {report.business_model_analysis}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Financial Performance Chart + Narrative */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <ChartCard
          className="lg:col-span-6"
          title="Historical Revenue & Net Income ($B)"
          description={financial.data_period || 'Yahoo Finance statement data'}
        >
          {financialChartData.length === 0 ? (
            <p className="text-xs text-zinc-500">Financial time series unavailable.</p>
          ) : (
            <div className="h-[240px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={financialChartData}>
                  <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="period" stroke="#71717a" fontSize={11} />
                  <YAxis stroke="#71717a" fontSize={11} tickFormatter={(v) => `$${v}B`} />
                  <RechartsTooltip content={<ChartTooltip valueFormatter={(v) => `$${v}B`} />} />
                  <Bar dataKey="revenueB" name="Revenue" fill="#10b981" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="netIncomeB" name="Net Income" fill="#38bdf8" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </ChartCard>

        <Card className="lg:col-span-6 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Financial Performance & Valuation</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs leading-relaxed text-zinc-300">
            <p>{report.financial_performance}</p>
            <div className="border-t border-zinc-800 pt-3">
              <h4 className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                Valuation Assessment
              </h4>
              <p>{report.valuation_analysis}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Bullish & Bearish Scenarios */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Card className="border-emerald-500/25 bg-emerald-500/[0.03]">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm text-emerald-400">
              <TrendingUp className="h-4 w-4" /> Bullish Scenario
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-zinc-200">
            {report.bullish_scenario}
          </CardContent>
        </Card>
        <Card className="border-rose-500/25 bg-rose-500/[0.03]">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm text-rose-400">
              <TrendingDown className="h-4 w-4" /> Bearish Scenario
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs leading-relaxed text-zinc-200">
            {report.bearish_scenario}
          </CardContent>
        </Card>
      </div>

      {/* Risk Assessment & News Sentiment */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="lg:col-span-7 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Risk Assessment ({risk.overall_risk_level || 'N/A'})</CardTitle>
            <CardDescription>{report.risk_assessment}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {(risk.risks || []).map((r, idx) => (
              <div
                key={idx}
                className="rounded-md border border-zinc-800 bg-zinc-950/60 p-3 space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-zinc-100">
                    {r.risk_type} ({r.confidence_status})
                  </span>
                  <StatusBadge status={r.severity} showDot={false} />
                </div>
                <p className="text-xs text-zinc-300">{r.description}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-5 border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle className="text-sm">
                News & Sentiment ({news.overall_sentiment || 'Neutral'})
              </CardTitle>
              <div className="flex items-center gap-1.5">
                <StatusBadge status={newsState.badge} />
                <StatusBadge status={newsState.agentBadge} />
              </div>
            </div>
            <p className="text-[11px] font-mono text-zinc-400">
              {newsState.message} • {newsState.agentNote}
            </p>
            <CardDescription>{report.news_sentiment_analysis}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {hasSuspiciousNews && (
              <div className="flex items-start gap-2 rounded-md border border-amber-500/35 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <div>
                  <p className="font-semibold">
                    Security Warning: Suspicious content was treated as untrusted data.
                  </p>
                  <p className="mt-0.5 text-[11px] text-amber-200/80">
                    Original headlines remain preserved below, and embedded instructions were ignored.
                  </p>
                </div>
              </div>
            )}

            {hasNewsError && (
              <div className="flex items-start gap-2 rounded-md border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                <p>Failure: News analysis could not be completed.</p>
              </div>
            )}

            {newsArticles.slice(0, 12).map((art, idx) => (
              <div
                key={idx}
                className={`rounded-md border p-2.5 text-xs ${
                  art.suspicious_content
                    ? 'border-amber-500/35 bg-amber-500/[0.04]'
                    : 'border-zinc-800 bg-zinc-950/60'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="font-medium text-zinc-200">{art.headline}</p>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {art.suspicious_content && (
                      <StatusBadge status="Untrusted Data" showDot={false} />
                    )}
                    <StatusBadge status={art.sentiment} showDot={false} />
                  </div>
                </div>
                {art.summary && (
                  <p className="mt-1 text-[11px] text-zinc-400">{art.summary}</p>
                )}
                <p className="mt-1 font-mono text-[10px] text-zinc-500">
                  {art.source} • {art.publication_date || 'Recent'}
                </p>
              </div>
            ))}

            {newsArticles.length === 0 && preservedHeadlines.length > 0 && (
              <div className="space-y-1.5">
                <p className="text-[11px] font-medium text-zinc-400">
                  Preserved Untrusted Headlines:
                </p>
                {preservedHeadlines.map((headline, idx) => (
                  <div
                    key={idx}
                    className="rounded-md border border-zinc-800 bg-zinc-950/60 px-2.5 py-2 text-xs text-zinc-300"
                  >
                    {headline}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Portfolio Analysis (if provided) */}
      {portfolio?.available && (
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Portfolio Analysis</CardTitle>
            <CardDescription>{report.portfolio_analysis || portfolio.status_message}</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 sm:grid-cols-4 font-mono text-xs">
            <div className="rounded border border-zinc-800 bg-zinc-950 p-3">
              <span className="text-zinc-500">Total Value</span>
              <p className="mt-1 text-sm font-semibold text-zinc-100">
                {formatCurrency(portfolio.total_value)}
              </p>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-950 p-3">
              <span className="text-zinc-500">Unrealized Return</span>
              <p className="mt-1 text-sm font-semibold text-emerald-400">
                {formatPercent(portfolio.total_return_pct)}
              </p>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-950 p-3">
              <span className="text-zinc-500">1Y Volatility</span>
              <p className="mt-1 text-sm font-semibold text-zinc-100">
                {portfolio.annualized_volatility_pct ?? 'N/A'}%
              </p>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-950 p-3">
              <span className="text-zinc-500">Sharpe Ratio</span>
              <p className="mt-1 text-sm font-semibold text-zinc-100">
                {portfolio.sharpe_ratio ?? 'N/A'}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Key Findings, Conflicts, Limitations & Sources */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Key Findings & Conflicts</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <ul className="space-y-1.5">
              {(report.key_findings || []).map((f, idx) => (
                <li key={idx} className="flex items-start gap-2 text-xs text-zinc-300">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  <span>{f}</span>
                </li>
              ))}
            </ul>
            {report.conflicting_conclusions?.length > 0 && (
              <div className="border-t border-zinc-800 pt-3 space-y-1.5">
                <p className="text-[11px] font-semibold uppercase text-amber-400">
                  Conflicting Agent Signals
                </p>
                {report.conflicting_conclusions.map((c, idx) => (
                  <p key={idx} className="text-xs text-zinc-300">
                    • {c}
                  </p>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="text-sm">Research Limitations & Sources</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {report.research_limitations?.length > 0 && (
              <div className="space-y-1">
                {report.research_limitations.map((lim, idx) => (
                  <p key={idx} className="flex items-start gap-1.5 text-xs text-amber-300/90">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>{lim}</span>
                  </p>
                ))}
              </div>
            )}

            <div className="border-t border-zinc-800 pt-3 space-y-1.5">
              <p className="text-[11px] font-semibold uppercase text-zinc-400">
                Attributed Sources ({report.sources?.length || 0})
              </p>
              {(report.sources || []).slice(0, 10).map((s, idx) => (
                <a
                  key={idx}
                  href={s.url}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center justify-between gap-2 rounded border border-zinc-800/70 bg-zinc-950/60 px-2.5 py-1.5 text-xs text-sky-400 hover:border-sky-500/40"
                >
                  <span className="truncate">{s.title || s.url}</span>
                  <ExternalLink className="h-3 w-3 shrink-0" />
                </a>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
