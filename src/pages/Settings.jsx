import React, { useState } from 'react';
import { Save, RotateCcw, Shield, Cpu, Sliders, Bell, Palette, UserCheck } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { useApp } from '@/context/AppContext';
import { RESEARCH_TYPES, EXCHANGES } from '@/data/mockResearch';

export default function Settings() {
  const { user, settings, updateSettings, resetSettings, addToast } = useApp();
  const [draft, setDraft] = useState(settings);

  const handleField = (key, value) => {
    setDraft((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    await updateSettings(draft);
    addToast({
      title: 'Preferences saved',
      description: 'Settings synced to your user profile and browser storage.',
      variant: 'success',
    });
  };

  const handleReset = () => {
    resetSettings();
    setTimeout(() => {
      try {
        const saved = localStorage.getItem('research_desk_settings_v1');
        if (saved) setDraft(JSON.parse(saved));
      } catch {
        // fallback handled
      }
    }, 20);
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <PageHeader
        title="Platform Settings"
        description="Configure desk identity, visual density, preferred LLM routing, default research presets, and alert behavior. Preferences persist locally via localStorage."
        actions={
          <div className="flex items-center gap-2.5">
            <Button type="button" variant="outline" size="sm" onClick={handleReset}>
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Defaults
            </Button>
            <Button type="submit" size="sm">
              <Save className="h-3.5 w-3.5" />
              Save Settings
            </Button>
          </div>
        }
      />

      {/* Authenticated User Profile + Security Banner */}
      {user && (
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-md border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
                <UserCheck className="h-4 w-4" />
              </div>
              <div>
                <p className="text-sm font-semibold text-zinc-100">{user.name}</p>
                <p className="font-mono text-xs text-zinc-400">{user.email}</p>
              </div>
            </div>
            <span className="font-mono text-[11px] text-zinc-500">
              Account ID: {user.id}
            </span>
          </CardContent>
        </Card>
      )}

      {/* Security Banner */}
      <div className="flex items-start gap-3 rounded-lg border border-emerald-500/25 bg-emerald-500/[0.05] px-4 py-3 text-xs text-zinc-300">
        <Shield className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
        <div>
          <p className="font-semibold text-zinc-100">
            Zero-Key Frontend Security Architecture
          </p>
          <p className="mt-0.5 text-zinc-400">
            API keys for Google Gemini, OpenRouter, Groq, NewsAPI, and Tavily are never stored,
            requested, or exposed in frontend state or VITE environment variables. All credentials remain strictly server-side in Phase 2+.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* 1. General Settings */}
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Sliders className="h-4 w-4 text-emerald-400" />
              General Settings
            </CardTitle>
            <CardDescription>Desk profile, reporting currency, and regional coverage</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-300">Desk / Workspace Name</label>
              <Input
                value={draft.deskName}
                onChange={(e) => handleField('deskName', e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-300">Analyst Display Name</label>
              <Input
                value={draft.analystName}
                onChange={(e) => handleField('analystName', e.target.value)}
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-300">Base Currency</label>
                <select
                  value={draft.currency}
                  onChange={(e) => handleField('currency', e.target.value)}
                  className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-sm text-zinc-100"
                >
                  <option value="USD">USD ($)</option>
                  <option value="EUR">EUR (€)</option>
                  <option value="GBP">GBP (£)</option>
                  <option value="JPY">JPY (¥)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-300">Primary Region</label>
                <select
                  value={draft.marketRegion}
                  onChange={(e) => handleField('marketRegion', e.target.value)}
                  className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-sm text-zinc-100"
                >
                  <option value="US & Global ADRs">US & Global ADRs</option>
                  <option value="North America">North America</option>
                  <option value="Europe (Developed)">Europe (Developed)</option>
                  <option value="Asia-Pacific">Asia-Pacific</option>
                </select>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* 2. Appearance */}
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Palette className="h-4 w-4 text-sky-400" />
              Appearance
            </CardTitle>
            <CardDescription>Dark terminal palette & interface density controls</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-300">Dark Surface Tone</label>
              <div className="grid grid-cols-2 gap-2.5">
                {[
                  { id: 'obsidian', label: 'Obsidian Charcoal (#09090b)' },
                  { id: 'midnight', label: 'Midnight Terminal (#06070a)' },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => handleField('surfaceTheme', opt.id)}
                    className={`rounded-md border px-3 py-2 text-left text-xs font-medium transition-colors ${
                      draft.surfaceTheme === opt.id
                        ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-300'
                        : 'border-zinc-800 bg-zinc-950/60 text-zinc-400 hover:border-zinc-700'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5">
              <div>
                <p className="text-xs font-medium text-zinc-200">Compact Layout Density</p>
                <p className="text-[11px] text-zinc-500">Tighten vertical spacing on high-res monitors</p>
              </div>
              <Switch
                checked={draft.compactDensity}
                onCheckedChange={(val) => handleField('compactDensity', val)}
              />
            </div>

            <div className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5">
              <div>
                <p className="text-xs font-medium text-zinc-200">Show Market Overview Strip</p>
                <p className="text-[11px] text-zinc-500">Display benchmark indices on the main Dashboard</p>
              </div>
              <Switch
                checked={draft.showMarketStrip}
                onCheckedChange={(val) => handleField('showMarketStrip', val)}
              />
            </div>
          </CardContent>
        </Card>

        {/* 3. LLM Preferences */}
        <Card className="border-zinc-800/90 bg-[#111115]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Cpu className="h-4 w-4 text-emerald-400" />
              LLM Preferences
            </CardTitle>
            <CardDescription>
              Select preferred inference provider for research orchestration (Gemini → OpenRouter → Groq)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <label className="text-xs font-medium text-zinc-300">Preferred LLM Provider</label>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                {[
                  { name: 'Google Gemini', tag: 'Primary' },
                  { name: 'OpenRouter', tag: '1st Fallback' },
                  { name: 'Groq', tag: '2nd Fallback' },
                ].map((prov) => (
                  <button
                    key={prov.name}
                    type="button"
                    onClick={() => handleField('preferredProvider', prov.name)}
                    className={`rounded-md border p-3 text-left transition-colors ${
                      draft.preferredProvider === prov.name
                        ? 'border-emerald-500/50 bg-emerald-500/10'
                        : 'border-zinc-800 bg-zinc-950/60 hover:border-zinc-700'
                    }`}
                  >
                    <p className="font-mono text-[10px] uppercase text-zinc-400">
                      {prov.tag}
                    </p>
                    <p className="mt-0.5 text-xs font-semibold text-zinc-100">
                      {prov.name}
                    </p>
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5">
              <div>
                <p className="text-xs font-medium text-zinc-200">Automatic Failover Routing</p>
                <p className="text-[11px] text-zinc-500">Cascade to OpenRouter / Groq if primary throttles</p>
              </div>
              <Switch
                checked={draft.autoFallback}
                onCheckedChange={(val) => handleField('autoFallback', val)}
              />
            </div>

            <div className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5">
              <div>
                <p className="text-xs font-medium text-zinc-200">Live Agent Telemetry Stream</p>
                <p className="text-[11px] text-zinc-500">Subscribe to WebSocket/SSE LangGraph events (Phase 2)</p>
              </div>
              <Switch
                checked={draft.streamAgentEvents}
                onCheckedChange={(val) => handleField('streamAgentEvents', val)}
              />
            </div>
          </CardContent>
        </Card>

        {/* 4. Default Research Settings & 5. Notification Preferences */}
        <div className="space-y-6">
          <Card className="border-zinc-800/90 bg-[#111115]">
            <CardHeader>
              <CardTitle className="text-sm">Default Research Settings</CardTitle>
              <CardDescription>Pre-populated defaults for New Research & Financial views</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">Default Research Type</label>
                  <select
                    value={draft.defaultResearchType}
                    onChange={(e) => handleField('defaultResearchType', e.target.value)}
                    className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-xs text-zinc-100"
                  >
                    {RESEARCH_TYPES.map((rt) => (
                      <option key={rt.id} value={rt.label}>
                        {rt.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-zinc-300">Default Exchange</label>
                  <select
                    value={draft.defaultExchange}
                    onChange={(e) => handleField('defaultExchange', e.target.value)}
                    className="flex h-9 w-full rounded-md border border-zinc-800 bg-zinc-950/70 px-3 text-xs text-zinc-100"
                  >
                    {EXCHANGES.map((ex) => (
                      <option key={ex} value={ex}>
                        {ex}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2.5">
                <div>
                  <p className="text-xs font-medium text-zinc-200">Include 6-Pillar Risk Matrix</p>
                  <p className="text-[11px] text-zinc-500">Attach severity breakdown to complete reports</p>
                </div>
                <Switch
                  checked={draft.includeRiskMatrix}
                  onCheckedChange={(val) => handleField('includeRiskMatrix', val)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="border-zinc-800/90 bg-[#111115]">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Bell className="h-4 w-4 text-amber-400" />
                Notification Preferences
              </CardTitle>
              <CardDescription>Configure in-app toast alerts for research and system events</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {[
                {
                  key: 'notifyReportComplete',
                  label: 'Research Report Completed',
                  sub: 'Notify when 7-agent report synthesis finishes',
                },
                {
                  key: 'notifyAgentFailure',
                  label: 'Agent Execution Errors',
                  sub: 'Alert immediately if an agent node enters Failed state',
                },
                {
                  key: 'notifyFallbackTriggered',
                  label: 'LLM Failover Activated',
                  sub: 'Notify when routing switches from Gemini to OpenRouter/Groq',
                },
                {
                  key: 'notifyWatchlistAlerts',
                  label: 'Watchlist Volatility Alerts',
                  sub: 'Trigger notice on ±3% intraday move (demo)',
                },
              ].map((item) => (
                <div
                  key={item.key}
                  className="flex items-center justify-between rounded-md border border-zinc-800/80 bg-zinc-950/60 px-3.5 py-2"
                >
                  <div>
                    <p className="text-xs font-medium text-zinc-200">{item.label}</p>
                    <p className="text-[11px] text-zinc-500">{item.sub}</p>
                  </div>
                  <Switch
                    checked={Boolean(draft[item.key])}
                    onCheckedChange={(val) => handleField(item.key, val)}
                  />
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </form>
  );
}
