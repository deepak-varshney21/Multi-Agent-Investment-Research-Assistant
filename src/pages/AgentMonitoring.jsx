import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  RefreshCw,
  Terminal,
  Cpu,
  Coins,
  Clock,
  Radio,
  FileText,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Circle,
  AlertOctagon,
  MinusCircle,
} from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { AgentTimeline } from '@/components/agents/AgentTimeline';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { useApp } from '@/context/AppContext';
import { formatDuration, formatNumber } from '@/utils/formatters';
import apiService from '@/services/api';
import { cn } from '@/utils/cn';

function LiveAgentCard({ agent, selected, onSelect }) {
  return (
    <Card
      onClick={() => onSelect?.(agent)}
      className={cn(
        'cursor-pointer border p-4 transition-all',
        selected
          ? 'border-emerald-500/50 bg-emerald-500/[0.04]'
          : 'border-zinc-800/90 bg-[#111115] hover:border-zinc-700',
        agent.status === 'Running' && !selected && 'border-sky-500/40',
        agent.status === 'Failed' && !selected && 'border-rose-500/40'
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-zinc-800 bg-zinc-900 font-mono text-xs font-bold text-zinc-200">
            {String(agent.step_order || agent.stepOrder).padStart(2, '0')}
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold text-zinc-100">{agent.name}</h3>
            <p className="truncate text-[11px] text-zinc-400">{agent.role}</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          {agent.output?.analysis_status === 'security_warning' && (
            <StatusBadge status="Security Warning" />
          )}
          <StatusBadge status={agent.status} />
        </div>
      </div>

      <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-zinc-400">
        {agent.description}
      </p>

      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-zinc-800/70 pt-3">
        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Clock className="h-3 w-3" /> Duration
          </span>
          <p className="font-mono text-xs font-medium text-zinc-200 tabular-nums">
            {agent.execution_time > 0 ? formatDuration(agent.execution_time) : '—'}
          </p>
        </div>

        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Coins className="h-3 w-3" /> Tokens
          </span>
          <p className="font-mono text-xs font-medium text-zinc-200 tabular-nums">
            {agent.tokens_used != null ? formatNumber(agent.tokens_used) : '—'}
          </p>
        </div>

        <div className="space-y-0.5">
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-zinc-500">
            <Cpu className="h-3 w-3" /> Provider
          </span>
          <p className="truncate font-mono text-xs font-medium text-zinc-200">
            {agent.llm_provider || '—'}
            {agent.fallback_used ? ' (FB)' : ''}
          </p>
        </div>
      </div>

      {agent.error ? (
        <div className="mt-3 flex items-start gap-2 rounded-md border border-rose-500/30 bg-rose-500/10 px-2.5 py-2">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
          <p className="line-clamp-1 text-[11px] text-rose-300">{agent.error}</p>
        </div>
      ) : (
        <div className="mt-3 rounded-md border border-zinc-800/80 bg-zinc-950/70 px-2.5 py-2">
          <p className="line-clamp-1 text-[11px] text-zinc-400">
            {agent.last_activity || 'Idle'}
          </p>
        </div>
      )}
    </Card>
  );
}

export default function AgentMonitoring() {
  const navigate = useNavigate();
  const { activeResearchId, agents: fallbackAgents, agentLogs: fallbackLogs } = useApp();

  const [monitorData, setMonitorData] = useState(null);
  const [logs, setLogs] = useState([]);
  const [selectedAgentId, setSelectedAgentId] = useState('research_agent');
  const [backendOnline, setBackendOnline] = useState(true);
  const [loading, setLoading] = useState(true);

  const fetchAgentTelemetry = useCallback(async () => {
    try {
      const [statusRes, logsRes] = await Promise.all([
        apiService.getAgentsStatus(activeResearchId),
        apiService.getAgentsLogs(activeResearchId),
      ]);
      setMonitorData(statusRes);
      setLogs(logsRes.logs || []);
      setBackendOnline(true);
    } catch {
      setBackendOnline(false);
    } finally {
      setLoading(false);
    }
  }, [activeResearchId]);

  useEffect(() => {
    fetchAgentTelemetry();
    const timer = setInterval(fetchAgentTelemetry, 3000);
    return () => clearInterval(timer);
  }, [fetchAgentTelemetry]);

  useEffect(() => {
    if (!activeResearchId) return undefined;
    const es = new EventSource(apiService.getResearchStreamUrl(activeResearchId));
    es.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        const payload = parsed.data || {};
        if (payload.agents) {
          setMonitorData((prev) => ({
            ...(prev || {}),
            research_id: activeResearchId,
            workflow_status: payload.status || prev?.workflow_status || 'running',
            progress_pct: payload.progress_pct ?? prev?.progress_pct ?? 0,
            agents: payload.agents,
          }));
        }
        if (payload.logs) {
          setLogs(payload.logs);
        }
      } catch {
        // Ignore keep-alives
      }
    };
    return () => es.close();
  }, [activeResearchId]);

  // Normalize either live backend agents or Phase 1 fallback agents
  const displayedAgents =
    backendOnline && monitorData?.agents
      ? monitorData.agents
      : fallbackAgents.map((a) => ({
          id: a.id,
          step_order: a.stepOrder,
          name: a.name,
          role: a.role,
          description: a.description,
          status: a.status,
          execution_time: a.executionTimeSec,
          llm_provider: a.llmProvider,
          model: a.model,
          fallback_used: false,
          tokens_used: a.tokensUsed,
          last_activity: a.lastActivity,
          error: null,
          output: null,
        }));

  const displayedLogs = backendOnline ? logs : fallbackLogs;
  const selectedAgent =
    displayedAgents.find((a) => a.id === selectedAgentId) || displayedAgents[0];

  const completedCount = displayedAgents.filter((a) => a.status === 'Completed').length;
  const runningCount = displayedAgents.filter((a) => a.status === 'Running').length;
  const failedCount = displayedAgents.filter((a) => a.status === 'Failed').length;
  const skippedCount = displayedAgents.filter((a) => a.status === 'Skipped').length;
  const progressPct =
    backendOnline && monitorData
      ? monitorData.progress_pct
      : Math.round((completedCount / displayedAgents.length) * 100);
  const totalTokens = displayedAgents.reduce((acc, a) => acc + (a.tokens_used || 0), 0);
  const totalExecSec = displayedAgents.reduce((acc, a) => acc + (a.execution_time || 0), 0);

  const timelineItems = displayedAgents.map((a) => ({
    id: a.id,
    name: a.name,
    status: a.status,
    executionTimeSec: a.execution_time,
    lastActivity: a.error || a.last_activity,
    timestamp: a.status,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Multi-Agent Execution Monitor"
        description="Live LangGraph observability across all seven AI agents via FastAPI & Server-Sent Events (SSE)."
        badge={
          <span
            className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[10px] font-medium ${
              backendOnline
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
                : 'border-amber-500/30 bg-amber-500/10 text-amber-400'
            }`}
          >
            <Radio className="h-3 w-3" />
            {backendOnline
              ? `LIVE SSE: ${monitorData?.research_id || 'AWAITING RUN'}`
              : 'BACKEND OFFLINE (DEMO VIEW)'}
          </span>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" variant="outline" onClick={fetchAgentTelemetry}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            {monitorData?.research_id &&
              ['completed', 'completed_with_warnings'].includes(monitorData.workflow_status) && (
                <Button
                  size="sm"
                  onClick={() => navigate(`/research/report/${monitorData.research_id}`)}
                >
                  <FileText className="h-3.5 w-3.5" />
                  View Generated Report
                </Button>
              )}
          </div>
        }
      />

      {/* Overall Workflow Progress */}
      <Card className="border-zinc-800/90 bg-[#111115]">
        <CardContent className="p-5">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="space-y-1">
              <div className="flex items-center gap-2.5">
                <span className="text-sm font-semibold text-zinc-100">
                  {monitorData?.company_name
                    ? `${monitorData.company_name} (${monitorData.ticker})`
                    : 'LangGraph Multi-Agent Pipeline'}
                </span>
                {monitorData?.research_id && (
                  <span className="rounded border border-zinc-700 bg-zinc-900 px-2 py-0.5 font-mono text-[10px] text-zinc-400">
                    {monitorData.research_id}
                  </span>
                )}
              </div>
              <p className="text-xs text-zinc-400">
                {completedCount} completed • {runningCount} running •{' '}
                {displayedAgents.length - completedCount - runningCount - failedCount - skippedCount}{' '}
                idle
                {skippedCount > 0 ? ` • ${skippedCount} skipped` : ''}
                {failedCount > 0 ? ` • ${failedCount} failed` : ''}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-6 font-mono text-xs tabular-nums">
              <div>
                <span className="text-zinc-500">Total Duration: </span>
                <span className="font-semibold text-zinc-100">
                  {formatDuration(totalExecSec)}
                </span>
              </div>
              <div>
                <span className="text-zinc-500">Total Tokens: </span>
                <span className="font-semibold text-zinc-100">
                  {formatNumber(totalTokens)}
                </span>
              </div>
              <div>
                <span className="text-zinc-500">Completion: </span>
                <span className="font-semibold text-emerald-400">{progressPct}%</span>
              </div>
            </div>
          </div>
          <Progress value={progressPct} className="mt-4 h-2" />
        </CardContent>
      </Card>

      {/* All 7 Agent Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {displayedAgents.map((agent) => (
          <LiveAgentCard
            key={agent.id}
            agent={agent}
            selected={selectedAgent?.id === agent.id}
            onSelect={(a) => setSelectedAgentId(a.id)}
          />
        ))}
      </div>

      {/* Bottom Observability Grid */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="lg:col-span-4 border-zinc-800/90 bg-[#111115]">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm">Execution Timeline</CardTitle>
            <CardDescription>Click any agent node to inspect outputs & telemetry</CardDescription>
          </CardHeader>
          <CardContent>
            <AgentTimeline
              agents={timelineItems}
              selectedId={selectedAgent?.id}
              onSelect={(a) => setSelectedAgentId(a.id)}
            />
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-8">
          {selectedAgent && (
            <Card className="border-zinc-800/90 bg-[#111115]">
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="flex items-center gap-2 text-base">
                      {selectedAgent.name}
                      <StatusBadge status={selectedAgent.status} />
                      {selectedAgent.fallback_used && (
                        <span className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] text-amber-300">
                          FALLBACK USED
                        </span>
                      )}
                    </CardTitle>
                    <CardDescription className="mt-1 font-mono text-[11px]">
                      Role: {selectedAgent.role} • Provider: {selectedAgent.llm_provider || 'N/A'} (
                      {selectedAgent.model || 'N/A'})
                    </CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-xs leading-relaxed text-zinc-300">
                  {selectedAgent.description}
                </p>

                {selectedAgent.error && (
                  <div className="rounded-md border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                    <strong>Agent Error:</strong> {selectedAgent.error}
                  </div>
                )}

                {selectedAgent.output?.analysis_status === 'security_warning' && (
                  <div className="rounded-md border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
                    <strong>Security Warning:</strong> Suspicious content was treated as untrusted data.
                  </div>
                )}

                {selectedAgent.output && (
                  <div className="space-y-1.5">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
                      Structured Agent Output Snapshot
                    </p>
                    <pre className="max-h-56 overflow-auto rounded-md border border-zinc-800 bg-zinc-950 p-3 font-mono text-[11px] text-zinc-300">
                      {JSON.stringify(selectedAgent.output, null, 2)}
                    </pre>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* Activity Logs */}
          <Card className="border-zinc-800/90 bg-[#0b0b0e]">
            <CardHeader className="flex flex-row items-center justify-between border-b border-zinc-800/80 py-3">
              <div className="flex items-center gap-2">
                <Terminal className="h-4 w-4 text-emerald-400" />
                <CardTitle className="font-mono text-xs uppercase tracking-wider">
                  Agent Activity Logs
                </CardTitle>
              </div>
              <span className="font-mono text-[10px] text-zinc-500">
                {displayedLogs.length} entries
              </span>
            </CardHeader>
            <CardContent className="max-h-[260px] space-y-1.5 overflow-y-auto p-4 font-mono text-[11px]">
              {displayedLogs.length === 0 ? (
                <p className="text-zinc-500">
                  No agent logs yet. Launch a workflow from New Research to stream live execution events.
                </p>
              ) : (
                displayedLogs.map((log, idx) => {
                  const color =
                    log.level === 'success'
                      ? 'text-emerald-400'
                      : log.level === 'error'
                      ? 'text-rose-400'
                      : 'text-sky-400';
                  return (
                    <div
                      key={log.id || idx}
                      className="flex flex-wrap items-baseline gap-2 border-b border-zinc-900 pb-1.5 last:border-0"
                    >
                      <span className="text-zinc-600 tabular-nums">
                        [{log.time || (log.timestamp || '').slice(11, 19)}]
                      </span>
                      <span className={`font-semibold ${color}`}>{log.agent}:</span>
                      <span className="text-zinc-300">{log.message}</span>
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
