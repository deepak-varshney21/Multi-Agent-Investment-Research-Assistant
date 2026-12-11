import React, { useState, useEffect, useCallback } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  Cpu,
  Activity,
  ShieldCheck,
  RefreshCw,
  AlertTriangle,
  Send,
  Loader2,
  Clock,
  ServerOff,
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
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { formatNumber } from '@/utils/formatters';
import { useApp } from '@/context/AppContext';
import apiService from '@/services/api';

const PROVIDER_COLORS = {
  gemini: '#10b981',
  openrouter: '#38bdf8',
  groq: '#f59e0b',
};

export default function LLMStatus() {
  const { settings, addToast } = useApp();
  const [statusData, setStatusData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState(null);

  // Interactive LLM Chat Diagnostic state
  const [prompt, setPrompt] = useState('Briefly summarize NVIDIA’s data center competitive moat in 2 sentences.');
  const [chatLoading, setChatLoading] = useState(false);
  const [chatResult, setChatResult] = useState(null);
  const [chatError, setChatError] = useState(null);

  const fetchLlmStatus = useCallback(
    async (verify = false) => {
      if (verify) {
        setVerifying(true);
      } else {
        setLoading((prev) => (statusData ? prev : true));
      }
      setError(null);

      try {
        const data = await apiService.getLlmStatus(verify);
        setStatusData(data);
        if (verify) {
          addToast({
            title: 'Live Provider Verification Complete',
            description: 'Checked connectivity and credentials across configured LLM providers.',
            variant: 'success',
          });
        }
      } catch (err) {
        setError(err.message || 'Unable to connect to FastAPI backend.');
      } finally {
        setLoading(false);
        setVerifying(false);
      }
    },
    [addToast, statusData]
  );

  useEffect(() => {
    fetchLlmStatus(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleTestChat = async (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    setChatLoading(true);
    setChatError(null);

    try {
      const res = await apiService.sendLlmChat({
        prompt: prompt.trim(),
        temperature: 0.5,
        max_tokens: 400,
      });
      setChatResult(res);
      addToast({
        title: `LLM Response via ${res.provider}`,
        description: res.fallback_used
          ? `Fallback activated (${res.execution_time}s).`
          : `Completed via primary provider in ${res.execution_time}s.`,
        variant: res.fallback_used ? 'warning' : 'success',
      });
      await fetchLlmStatus(false);
    } catch (err) {
      setChatError(err.message || 'LLM generation failed.');
      addToast({
        title: 'LLM Request Failed',
        description: err.message,
        variant: 'error',
      });
      await fetchLlmStatus(false);
    } finally {
      setChatLoading(false);
    }
  };

  const providers = statusData?.providers || [];
  const stats = statusData?.statistics || {
    total_requests: 0,
    successful_requests: 0,
    failed_requests: 0,
    fallback_count: 0,
    avg_execution_time: 0,
    total_tokens: 0,
    provider_requests: {},
  };

  const chartData = providers.map((p) => ({
    provider: p.display_name,
    successful: p.successful_requests,
    failed: p.failed_requests,
    fill: PROVIDER_COLORS[p.name] || '#10b981',
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="LLM Provider Status & Fallback Mesh"
        description="Live backend telemetry and cascading failover architecture across Google Gemini, OpenRouter, and Groq. API credentials remain strictly server-side."
        badge={
          <span className="inline-flex items-center gap-1 rounded border border-emerald-500/25 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] text-emerald-400">
            <ShieldCheck className="h-3 w-3" />
            {error ? 'BACKEND OFFLINE' : 'FASTAPI LIVE TELEMETRY'}
          </span>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => fetchLlmStatus(false)}
              disabled={loading || verifying}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh Stats
            </Button>
            <Button
              size="sm"
              onClick={() => fetchLlmStatus(true)}
              disabled={loading || verifying}
            >
              {verifying ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <ShieldCheck className="h-3.5 w-3.5" />
              )}
              Verify Live Connections
            </Button>
          </div>
        }
      />

      {/* Error State if Backend Unreachable */}
      {error && (
        <div className="flex flex-col gap-3 rounded-lg border border-rose-500/30 bg-rose-500/[0.06] p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <ServerOff className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
            <div className="space-y-1">
              <p className="text-sm font-semibold text-zinc-100">
                Unable to reach FastAPI Backend ({apiService.config.baseUrl})
              </p>
              <p className="text-xs text-zinc-400">
                {error} — Start the Phase 2 backend with{' '}
                <code className="rounded bg-zinc-900 px-1.5 py-0.5 font-mono text-[11px] text-zinc-200">
                  uvicorn backend.main:app --reload
                </code>
              </p>
            </div>
          </div>
          <Button variant="outline" size="sm" onClick={() => fetchLlmStatus(false)}>
            Retry Connection
          </Button>
        </div>
      )}

      {loading && !statusData ? (
        <LoadingState label="Querying centralized LLM Manager telemetry..." rows={4} />
      ) : !statusData && error ? (
        <EmptyState
          icon={ServerOff}
          title="Backend Telemetry Unavailable"
          description="Start the FastAPI server on port 8000 to inspect live provider health, request metrics, and fallback activity."
          action={
            <Button size="sm" onClick={() => fetchLlmStatus(false)}>
              <RefreshCw className="h-3.5 w-3.5" />
              Retry Backend Check
            </Button>
          }
        />
      ) : (
        <>
          {/* Live Monitoring KPI Row */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Successful Requests"
              value={formatNumber(stats.successful_requests)}
              delta={`${stats.total_requests} total`}
              trend="up"
              subtext={
                statusData?.last_successful_request
                  ? `Last via ${statusData.last_successful_request.provider}`
                  : 'Awaiting first inference'
              }
              icon={CheckCircle2}
            />
            <StatCard
              label="Failed Requests"
              value={formatNumber(stats.failed_requests)}
              delta={stats.failed_requests === 0 ? 'Healthy' : 'Check Logs'}
              trend={stats.failed_requests === 0 ? 'up' : 'down'}
              subtext="Terminal failures after fallback"
              icon={AlertTriangle}
            />
            <StatCard
              label="Fallback Activations"
              value={formatNumber(stats.fallback_count)}
              delta={statusData?.fallback_enabled ? 'Chain Active' : 'Single Provider'}
              trend="neutral"
              subtext="Auto-routed to OpenRouter / Groq"
              icon={RefreshCw}
            />
            <StatCard
              label="Avg Execution / Tokens"
              value={`${stats.avg_execution_time}s`}
              delta={`${formatNumber(stats.total_tokens, { compact: true })} tokens`}
              trend="neutral"
              subtext={`Primary: ${statusData?.primary_provider?.toUpperCase() || 'GEMINI'}`}
              icon={Clock}
            />
          </div>

          {/* Visual Fallback Flow: Gemini -> OpenRouter -> Groq */}
          <Card className="border-zinc-800/90 bg-[#111115]">
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="text-sm">Automated Fallback Routing Chain</CardTitle>
                  <CardDescription>
                    Centralized LLM Manager priority order (UI preference: {settings.preferredProvider})
                  </CardDescription>
                </div>
                <span className="font-mono text-[11px] text-zinc-400">
                  Active Route:{' '}
                  <strong className="text-emerald-400">
                    {statusData?.current_provider?.toUpperCase()}
                  </strong>
                </span>
              </div>
            </CardHeader>
            <CardContent>
              {providers.length === 0 ? (
                <EmptyState
                  title="No LLM providers registered"
                  description="Configure GEMINI_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY in backend .env."
                />
              ) : (
                <div className="flex flex-col items-stretch gap-3 md:flex-row md:items-center">
                  {providers.map((provider, idx) => (
                    <React.Fragment key={provider.name}>
                      <div
                        className={`flex-1 rounded-lg border p-4 transition-all ${
                          provider.verified
                            ? 'border-emerald-500/40 bg-emerald-500/[0.05]'
                            : provider.configured
                            ? 'border-zinc-800 bg-zinc-950/70'
                            : 'border-zinc-800/60 bg-zinc-950/40 opacity-75'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
                            {provider.role}
                          </span>
                          <StatusBadge status={provider.status} />
                        </div>
                        <p className="mt-2 text-base font-semibold text-zinc-100">
                          {provider.display_name}
                        </p>
                        <p className="mt-0.5 truncate font-mono text-[11px] text-zinc-400">
                          {provider.model}
                        </p>
                        <div className="mt-3 flex items-center justify-between border-t border-zinc-800/80 pt-2.5 font-mono text-[11px] text-zinc-400 tabular-nums">
                          <span>
                            {provider.configured ? 'Key Configured' : 'Not Configured'}
                          </span>
                          <span>
                            {provider.success_rate !== null
                              ? `${provider.success_rate}% OK`
                              : '0 reqs'}
                          </span>
                        </div>
                      </div>

                      {idx < providers.length - 1 && (
                        <div className="flex items-center justify-center py-1 md:py-0">
                          <div className="flex items-center gap-1 rounded-full border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-[10px] font-mono text-zinc-400">
                            <span>FAILOVER</span>
                            <ArrowRight className="h-3.5 w-3.5 text-emerald-400 rotate-90 md:rotate-0" />
                          </div>
                        </div>
                      )}
                    </React.Fragment>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Detailed Provider Cards */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            {providers.map((p) => (
              <Card key={p.name} className="border-zinc-800/90 bg-[#111115]">
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
                        Priority {p.priority} — {p.role}
                      </span>
                      <CardTitle className="mt-1 text-base">{p.display_name}</CardTitle>
                    </div>
                    <StatusBadge status={p.status} />
                  </div>
                  <CardDescription className="pt-1">{p.status_detail}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="rounded-md border border-zinc-800/80 bg-zinc-950/70 px-3 py-2">
                    <span className="text-[10px] uppercase tracking-wider text-zinc-500">
                      Configured Model
                    </span>
                    <p className="mt-0.5 truncate font-mono text-xs text-zinc-200">{p.model}</p>
                  </div>

                  <div className="grid grid-cols-2 gap-2.5">
                    <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-2.5">
                      <span className="flex items-center gap-1 text-[10px] uppercase text-zinc-500">
                        <Activity className="h-3 w-3" /> Requests
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
                        {formatNumber(p.requests)}
                      </p>
                    </div>

                    <div className="rounded-md border border-zinc-800/80 bg-zinc-950/60 p-2.5">
                      <span className="flex items-center gap-1 text-[10px] uppercase text-zinc-500">
                        <Cpu className="h-3 w-3" /> Total Tokens
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-zinc-100 tabular-nums">
                        {formatNumber(p.tokens.total_tokens, { compact: true })}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between rounded-md border border-zinc-800/70 bg-zinc-900/40 px-3 py-2 text-xs">
                    <span className="font-mono text-emerald-400 tabular-nums">
                      {p.successful_requests} ok / {p.failed_requests} failed
                    </span>
                    <span className="font-mono text-zinc-400 tabular-nums">
                      Avg {p.avg_execution_time}s
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Interactive Test Console + Live Telemetry Chart & Events */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            {/* Live Chat Diagnostic */}
            <Card className="lg:col-span-6 border-zinc-800/90 bg-[#111115]">
              <CardHeader>
                <CardTitle className="text-sm">
                  Centralized LLM Manager Diagnostic (POST /api/llm/chat)
                </CardTitle>
                <CardDescription>
                  Dispatch a live prompt through Gemini → OpenRouter → Groq and observe real latency, provider selection, and token usage.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleTestChat} className="flex gap-2">
                  <Input
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder="Enter an investment research test prompt..."
                    disabled={chatLoading}
                  />
                  <Button type="submit" disabled={chatLoading || !prompt.trim()}>
                    {chatLoading ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Send className="h-4 w-4" />
                    )}
                    Send
                  </Button>
                </form>

                {chatError && (
                  <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                    {chatError}
                  </div>
                )}

                {chatResult ? (
                  <div className="space-y-2.5 rounded-md border border-zinc-800 bg-zinc-950/70 p-3.5">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-2 font-mono text-[11px]">
                      <span className="text-emerald-400">
                        provider: {chatResult.provider} ({chatResult.model})
                      </span>
                      <span className="text-zinc-400">
                        {chatResult.execution_time}s • fallback:{' '}
                        {chatResult.fallback_used ? 'YES' : 'NO'}
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed text-zinc-200 whitespace-pre-wrap">
                      {chatResult.content}
                    </p>
                    <div className="pt-1 font-mono text-[10px] text-zinc-500">
                      Tokens: in={chatResult.usage?.input_tokens ?? 'null'} | out=
                      {chatResult.usage?.output_tokens ?? 'null'} | total=
                      {chatResult.usage?.total_tokens ?? 'null'}
                    </div>
                  </div>
                ) : (
                  <div className="rounded-md border border-dashed border-zinc-800 p-6 text-center text-xs text-zinc-500">
                    Submit a prompt to test live inference and view the standardized LLM response payload.
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Request Breakdown Chart */}
            <ChartCard
              className="lg:col-span-6"
              title="Provider Request & Fallback Activity"
              description="Live cumulative successful vs. failed calls recorded since backend startup"
            >
              {stats.total_requests === 0 &&
              providers.every((p) => p.requests === 0) ? (
                <EmptyState
                  title="No requests recorded yet"
                  description="Send a diagnostic prompt on the left or call POST /api/llm/chat to populate live provider charts."
                  className="py-8"
                />
              ) : (
                <div className="h-[220px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={chartData}
                      margin={{ top: 8, right: 8, left: -16, bottom: 0 }}
                    >
                      <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
                      <XAxis
                        dataKey="provider"
                        stroke="#71717a"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis
                        stroke="#71717a"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                        allowDecimals={false}
                      />
                      <RechartsTooltip content={<ChartTooltip />} />
                      <Bar
                        dataKey="successful"
                        name="Successful"
                        fill="#10b981"
                        radius={[3, 3, 0, 0]}
                      />
                      <Bar
                        dataKey="failed"
                        name="Failed"
                        fill="#f43f5e"
                        radius={[3, 3, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}

              {statusData?.recent_events?.length > 0 && (
                <div className="mt-4 space-y-1.5 border-t border-zinc-800/80 pt-3">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
                    Recent Fallback & Request Events
                  </p>
                  {statusData.recent_events.slice(0, 4).map((ev, idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between gap-2 font-mono text-[11px] text-zinc-400"
                    >
                      <span className="truncate">{ev.detail}</span>
                      <span className="shrink-0 text-zinc-500">{ev.execution_time}s</span>
                    </div>
                  ))}
                </div>
              )}
            </ChartCard>
          </div>
        </>
      )}
    </div>
  );
}
