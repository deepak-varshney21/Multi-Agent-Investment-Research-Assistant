import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { INITIAL_AGENTS, INITIAL_AGENT_LOGS } from '@/data/mockAgents';
import apiService, {
  clearAuthTokens,
  getAuthTokens,
  setAuthExpiredHandler,
  setAuthTokens,
} from '@/services/api';

const SETTINGS_STORAGE_KEY = 'research_desk_settings_v1';

export const DEFAULT_SETTINGS = {
  deskName: 'Alpha Core Institutional Desk',
  analystName: 'Senior Portfolio Strategist',
  currency: 'USD',
  marketRegion: 'US & Global ADRs',
  surfaceTheme: 'obsidian',
  compactDensity: false,
  showMarketStrip: true,
  preferredProvider: 'Google Gemini',
  autoFallback: true,
  streamAgentEvents: true,
  defaultResearchType: 'Complete Company Analysis',
  defaultExchange: 'NASDAQ',
  defaultFinancialPeriod: '5Y',
  includeRiskMatrix: true,
  notifyReportComplete: true,
  notifyAgentFailure: true,
  notifyFallbackTriggered: true,
  notifyWatchlistAlerts: false,
};

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [settings, setSettings] = useState(() => {
    try {
      const saved = localStorage.getItem(SETTINGS_STORAGE_KEY);
      if (saved) return { ...DEFAULT_SETTINGS, ...JSON.parse(saved) };
    } catch {
      // Ignore malformed storage
    }
    return DEFAULT_SETTINGS;
  });

  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [activeResearchId, setActiveResearchId] = useState(null);
  const [agents] = useState(INITIAL_AGENTS);
  const [agentLogs] = useState(INITIAL_AGENT_LOGS);
  const [toasts, setToasts] = useState([]);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback(
    ({ title, description, variant = 'default', duration = 4000 }) => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev, { id, title, description, variant }]);
      if (duration > 0) {
        setTimeout(() => dismissToast(id), duration);
      }
      return id;
    },
    [dismissToast]
  );

  useEffect(() => {
    try {
      localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings));
    } catch {
      // Ignore storage quota issues
    }
  }, [settings]);

  useEffect(() => {
    setAuthExpiredHandler(() => {
      setUser(null);
      addToast({
        title: 'Session Expired',
        description: 'Your authentication session expired. Please sign in again.',
        variant: 'warning',
      });
    });
  }, [addToast]);

  useEffect(() => {
    let active = true;
    const tokens = getAuthTokens();
    if (!tokens?.access_token) {
      setAuthLoading(false);
      return undefined;
    }

    apiService
      .getMe()
      .then((profile) => {
        if (!active) return;
        setUser(profile);
        if (profile?.preferences && Object.keys(profile.preferences).length > 0) {
          setSettings((prev) => ({ ...prev, ...profile.preferences }));
        }
      })
      .catch(() => {
        if (active) {
          clearAuthTokens();
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    async ({ email, password }) => {
      const data = await apiService.login({ email, password });
      setAuthTokens(data);
      setUser(data.user);
      if (data.user?.preferences && Object.keys(data.user.preferences).length > 0) {
        setSettings((prev) => ({ ...prev, ...data.user.preferences }));
      }
      addToast({
        title: `Welcome back, ${data.user.name}`,
        description: 'Authenticated session active.',
        variant: 'success',
      });
      return data.user;
    },
    [addToast]
  );

  const register = useCallback(
    async ({ name, email, password }) => {
      const data = await apiService.register({ name, email, password });
      setAuthTokens(data);
      setUser(data.user);
      addToast({
        title: 'Account Created',
        description: `Signed in as ${data.user.email}`,
        variant: 'success',
      });
      return data.user;
    },
    [addToast]
  );

  const logout = useCallback(async () => {
    try {
      await apiService.logout();
    } catch {
      clearAuthTokens();
    }
    setUser(null);
    setActiveResearchId(null);
    addToast({
      title: 'Signed Out',
      description: 'Your session has been securely terminated.',
      variant: 'info',
    });
  }, [addToast]);

  const updateSettings = useCallback(
    async (partial) => {
      const merged = { ...settings, ...partial };
      setSettings(merged);
      if (user) {
        try {
          const updated = await apiService.updatePreferences(merged);
          setUser(updated);
        } catch {
          // Persisted locally even if offline
        }
      }
    },
    [settings, user]
  );

  const resetSettings = useCallback(async () => {
    setSettings(DEFAULT_SETTINGS);
    if (user) {
      try {
        const updated = await apiService.updatePreferences(DEFAULT_SETTINGS);
        setUser(updated);
      } catch {
        // Ignore
      }
    }
    addToast({
      title: 'Settings restored',
      description: 'All preferences have been reset to institutional defaults.',
      variant: 'info',
    });
  }, [addToast, user]);

  const value = {
    user,
    authLoading,
    isAuthenticated: Boolean(user),
    login,
    register,
    logout,
    settings,
    updateSettings,
    resetSettings,
    agents,
    agentLogs,
    activeResearchId,
    setActiveResearchId,
    toasts,
    addToast,
    dismissToast,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error('useApp must be used inside AppProvider');
  }
  return ctx;
}
