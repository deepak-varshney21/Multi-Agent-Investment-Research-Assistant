/**
 * Centralized API Service Layer (Phase 4: Production Auth, DB & Multi-Agent APIs)
 * -------------------------------------------------------------------------------
 * Handles JWT Bearer injection, automatic single-flight refresh token rotation,
 * and clean error normalization. Never stores secret API keys or JWT secrets.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';
const AUTH_STORAGE_KEY = 'research_desk_auth_v1';

export const API_CONFIG = {
  baseUrl: API_BASE_URL || window.location.origin,
  version: 'v1',
  mode: 'production',
};

let authExpiredHandler = null;
let refreshPromise = null;

export function setAuthExpiredHandler(handler) {
  authExpiredHandler = handler;
}

export function getAuthTokens() {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setAuthTokens(tokens) {
  try {
    if (!tokens) {
      localStorage.removeItem(AUTH_STORAGE_KEY);
      return;
    }
    localStorage.setItem(
      AUTH_STORAGE_KEY,
      JSON.stringify({
        access_token: tokens.access_token,
        refresh_token: tokens.refresh_token,
      })
    );
  } catch {
    // Ignore storage quota errors
  }
}

export function clearAuthTokens() {
  try {
    localStorage.removeItem(AUTH_STORAGE_KEY);
  } catch {
    // Ignore
  }
}

async function tryRefreshTokens() {
  if (refreshPromise) return refreshPromise;
  const tokens = getAuthTokens();
  if (!tokens?.refresh_token) return null;

  refreshPromise = (async () => {
    try {
      const resp = await fetch(`${API_BASE_URL}/api/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: tokens.refresh_token }),
      });
      if (!resp.ok) {
        clearAuthTokens();
        return null;
      }
      const data = await resp.json();
      setAuthTokens(data);
      return data;
    } catch {
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

async function request(endpoint, options = {}, { auth = true, retryOn401 = true } = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const tokens = getAuthTokens();
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };
  if (auth && tokens?.access_token) {
    headers.Authorization = `Bearer ${tokens.access_token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401 && auth && retryOn401 && tokens?.refresh_token) {
    const refreshed = await tryRefreshTokens();
    if (refreshed?.access_token) {
      return request(endpoint, options, { auth, retryOn401: false });
    }
    clearAuthTokens();
    authExpiredHandler?.();
  } else if (response.status === 401 && auth) {
    clearAuthTokens();
    authExpiredHandler?.();
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = data?.detail;
    const message =
      (typeof detail === 'object' ? detail?.message : detail) ||
      data?.message ||
      response.statusText ||
      `Request failed with status ${response.status}`;
    const err = new Error(message);
    err.status = response.status;
    err.detail = detail;
    throw err;
  }

  return data;
}

export const apiService = {
  config: API_CONFIG,
  request,

  // Auth Endpoints
  register: (payload) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }, { auth: false }),
  login: (payload) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }, { auth: false }),
  logout: () => {
    const tokens = getAuthTokens();
    return request('/api/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: tokens?.refresh_token || null }),
    }).finally(() => clearAuthTokens());
  },
  getMe: () => request('/api/auth/me'),
  updatePreferences: (preferences) =>
    request('/api/auth/preferences', {
      method: 'PUT',
      body: JSON.stringify({ preferences }),
    }),

  // Health & LLM Infrastructure Endpoints
  getHealth: () => request('/api/health', {}, { auth: false }),
  getReadiness: () => request('/api/ready', {}, { auth: false }),
  getSystemInfo: () => request('/api/system/info', {}, { auth: false }),
  getLlmProviders: (verify = false) =>
    request(`/api/llm/providers?verify=${verify ? 'true' : 'false'}`, {}, { auth: false }),
  getLlmStatus: (verify = false) =>
    request(`/api/llm/status?verify=${verify ? 'true' : 'false'}`, {}, { auth: false }),
  sendLlmChat: ({ prompt, temperature = 0.7, max_tokens = 1000 }) =>
    request(
      '/api/llm/chat',
      {
        method: 'POST',
        body: JSON.stringify({ prompt, temperature, max_tokens }),
      },
      { auth: false }
    ),

  // Multi-Agent Research & Persistent History Endpoints
  startResearch: ({
    company_name,
    ticker,
    exchange = 'NASDAQ',
    research_type = 'complete_analysis',
    portfolio_holdings = [],
  }) =>
    request('/api/research/start', {
      method: 'POST',
      body: JSON.stringify({
        company_name,
        ticker,
        exchange,
        research_type,
        portfolio_holdings,
      }),
    }),

  getResearchStatus: (researchId) => request(`/api/research/${researchId}`),
  getResearchReport: (researchId) => request(`/api/research/${researchId}/report`),
  getResearchHistory: ({
    page = 1,
    page_size = 8,
    search = '',
    status = 'ALL',
    research_type = 'ALL',
    date_from = '',
  } = {}) => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(page_size),
    });
    if (search) params.set('search', search);
    if (status && status !== 'ALL') params.set('status', status);
    if (research_type && research_type !== 'ALL') params.set('research_type', research_type);
    if (date_from) params.set('date_from', new Date(date_from).toISOString());
    return request(`/api/research/history?${params.toString()}`);
  },
  getResearchHistoryItem: (researchId) => request(`/api/research/history/${researchId}`),
  deleteResearchHistoryItem: (researchId) =>
    request(`/api/research/history/${researchId}`, { method: 'DELETE' }),

  getResearchStreamUrl: (researchId) => {
    const tokens = getAuthTokens();
    const tokenParam = tokens?.access_token
      ? `?token=${encodeURIComponent(tokens.access_token)}`
      : '';
    return `${API_BASE_URL}/api/research/${researchId}/stream${tokenParam}`;
  },

  // Agent Monitoring Endpoints
  getAgentsStatus: (researchId = null) =>
    request(
      researchId
        ? `/api/agents/status?research_id=${encodeURIComponent(researchId)}`
        : '/api/agents/status'
    ),
  getAgentsLogs: (researchId = null) =>
    request(
      researchId
        ? `/api/agents/logs?research_id=${encodeURIComponent(researchId)}`
        : '/api/agents/logs'
    ),

  // Watchlist Endpoints
  getWatchlist: (includeQuotes = true) =>
    request(`/api/watchlist?include_quotes=${includeQuotes ? 'true' : 'false'}`),
  addToWatchlist: ({ company_name, ticker_symbol, exchange = 'NASDAQ', sector = 'Equities' }) =>
    request('/api/watchlist', {
      method: 'POST',
      body: JSON.stringify({ company_name, ticker_symbol, exchange, sector }),
    }),
  removeFromWatchlist: (tickerSymbol) =>
    request(`/api/watchlist/${encodeURIComponent(tickerSymbol)}`, { method: 'DELETE' }),

  // Analytics & Dashboard Endpoints
  getDashboardSummary: () => request('/api/analytics/dashboard'),
  getCompanyFinancials: (ticker, basis = 'annual') =>
    request(`/api/analytics/financials/${encodeURIComponent(ticker)}?basis=${basis}`),
  analyzePortfolio: (holdings) =>
    request('/api/analytics/portfolio', {
      method: 'POST',
      body: JSON.stringify({ holdings }),
    }),
};

export default apiService;
