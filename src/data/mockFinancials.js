export const FINANCIAL_COMPANIES = [
  { ticker: 'NVDA', name: 'NVIDIA Corporation', sector: 'Semiconductors' },
  { ticker: 'MSFT', name: 'Microsoft Corporation', sector: 'Software & Cloud' },
  { ticker: 'AAPL', name: 'Apple Inc.', sector: 'Consumer Technology' },
  { ticker: 'GOOGL', name: 'Alphabet Inc.', sector: 'Digital Platforms' },
  { ticker: 'LLY', name: 'Eli Lilly and Company', sector: 'Healthcare / Pharma' },
];

export const FINANCIAL_DATA_BY_TICKER = {
  NVDA: {
    metrics: {
      profitMargin: 55.8,
      profitMarginDelta: '+6.9%',
      roe: 114.2,
      roeDelta: '+18.4%',
      debtToEquity: 0.16,
      debtToEquityDelta: '-0.08x',
      revenueCagr: '64.2%',
    },
    periods: {
      '1Y': [
        { period: 'Q1 26', revenue: 26.0, netIncome: 14.9, eps: 0.61, profitMargin: 57.3, roe: 112.0, debtToEquity: 0.19 },
        { period: 'Q2 26', revenue: 30.0, netIncome: 16.6, eps: 0.68, profitMargin: 55.3, roe: 115.4, debtToEquity: 0.18 },
        { period: 'Q3 26', revenue: 35.1, netIncome: 19.3, eps: 0.81, profitMargin: 55.0, roe: 116.8, debtToEquity: 0.17 },
        { period: 'Q4 26E', revenue: 38.4, netIncome: 21.4, eps: 0.89, profitMargin: 55.7, roe: 114.2, debtToEquity: 0.16 },
      ],
      '3Y': [
        { period: 'FY24 H1', revenue: 20.7, netIncome: 8.2, eps: 0.34, profitMargin: 39.6, roe: 62.1, debtToEquity: 0.41 },
        { period: 'FY24 H2', revenue: 40.2, netIncome: 21.5, eps: 0.86, profitMargin: 53.5, roe: 88.4, debtToEquity: 0.31 },
        { period: 'FY25 H1', revenue: 56.0, netIncome: 31.5, eps: 1.29, profitMargin: 56.2, roe: 105.0, debtToEquity: 0.22 },
        { period: 'FY25 H2', revenue: 73.5, netIncome: 40.7, eps: 1.70, profitMargin: 55.4, roe: 114.2, debtToEquity: 0.16 },
      ],
      '5Y': [
        { period: 'FY22', revenue: 26.9, netIncome: 9.75, eps: 0.39, profitMargin: 36.2, roe: 44.8, debtToEquity: 0.48 },
        { period: 'FY23', revenue: 27.0, netIncome: 4.37, eps: 0.18, profitMargin: 16.2, roe: 19.7, debtToEquity: 0.52 },
        { period: 'FY24', revenue: 60.9, netIncome: 29.76, eps: 1.20, profitMargin: 48.9, roe: 91.5, debtToEquity: 0.29 },
        { period: 'FY25', revenue: 129.5, netIncome: 72.2, eps: 2.99, profitMargin: 55.8, roe: 114.2, debtToEquity: 0.16 },
        { period: 'FY26E', revenue: 168.0, netIncome: 92.4, eps: 3.84, profitMargin: 55.0, roe: 108.5, debtToEquity: 0.13 },
      ],
    },
  },
  MSFT: {
    metrics: {
      profitMargin: 36.1,
      profitMarginDelta: '+1.4%',
      roe: 37.8,
      roeDelta: '+1.9%',
      debtToEquity: 0.29,
      debtToEquityDelta: '-0.05x',
      revenueCagr: '14.8%',
    },
    periods: {
      '1Y': [
        { period: 'Q1 26', revenue: 61.9, netIncome: 21.9, eps: 2.94, profitMargin: 35.4, roe: 36.4, debtToEquity: 0.32 },
        { period: 'Q2 26', revenue: 64.7, netIncome: 22.0, eps: 2.95, profitMargin: 34.0, roe: 36.9, debtToEquity: 0.31 },
        { period: 'Q3 26', revenue: 65.6, netIncome: 24.7, eps: 3.30, profitMargin: 37.6, roe: 37.5, debtToEquity: 0.30 },
        { period: 'Q4 26E', revenue: 69.2, netIncome: 25.1, eps: 3.38, profitMargin: 36.3, roe: 37.8, debtToEquity: 0.29 },
      ],
      '3Y': [
        { period: 'FY24 H1', revenue: 118.5, netIncome: 44.1, eps: 5.92, profitMargin: 37.2, roe: 35.2, debtToEquity: 0.38 },
        { period: 'FY24 H2', revenue: 126.6, netIncome: 44.0, eps: 5.89, profitMargin: 34.8, roe: 36.1, debtToEquity: 0.35 },
        { period: 'FY25 H1', revenue: 129.8, netIncome: 46.7, eps: 6.25, profitMargin: 36.0, roe: 37.1, debtToEquity: 0.31 },
        { period: 'FY25 H2', revenue: 138.4, netIncome: 49.9, eps: 6.68, profitMargin: 36.1, roe: 37.8, debtToEquity: 0.29 },
      ],
      '5Y': [
        { period: 'FY22', revenue: 198.3, netIncome: 72.7, eps: 9.65, profitMargin: 36.7, roe: 43.7, debtToEquity: 0.46 },
        { period: 'FY23', revenue: 211.9, netIncome: 72.4, eps: 9.68, profitMargin: 34.1, roe: 38.8, debtToEquity: 0.39 },
        { period: 'FY24', revenue: 245.1, netIncome: 88.1, eps: 11.80, profitMargin: 35.9, roe: 37.1, debtToEquity: 0.33 },
        { period: 'FY25', revenue: 268.2, netIncome: 96.6, eps: 12.93, profitMargin: 36.0, roe: 37.8, debtToEquity: 0.29 },
        { period: 'FY26E', revenue: 304.0, netIncome: 110.2, eps: 14.75, profitMargin: 36.3, roe: 38.4, debtToEquity: 0.25 },
      ],
    },
  },
  AAPL: {
    metrics: {
      profitMargin: 26.4,
      profitMarginDelta: '+0.9%',
      roe: 148.5,
      roeDelta: '+4.2%',
      debtToEquity: 1.46,
      debtToEquityDelta: '-0.12x',
      revenueCagr: '5.6%',
    },
    periods: {
      '1Y': [
        { period: 'Q1 26', revenue: 90.8, netIncome: 23.6, eps: 1.53, profitMargin: 26.0, roe: 145.0, debtToEquity: 1.54 },
        { period: 'Q2 26', revenue: 85.8, netIncome: 21.4, eps: 1.40, profitMargin: 24.9, roe: 146.8, debtToEquity: 1.51 },
        { period: 'Q3 26', revenue: 94.9, netIncome: 25.1, eps: 1.64, profitMargin: 26.4, roe: 147.9, debtToEquity: 1.48 },
        { period: 'Q4 26E', revenue: 124.2, netIncome: 34.4, eps: 2.27, profitMargin: 27.7, roe: 148.5, debtToEquity: 1.46 },
      ],
      '3Y': [
        { period: 'FY24 H1', revenue: 210.3, netIncome: 57.5, eps: 3.71, profitMargin: 27.3, roe: 142.0, debtToEquity: 1.68 },
        { period: 'FY24 H2', revenue: 180.7, netIncome: 46.5, eps: 3.04, profitMargin: 25.7, roe: 144.2, debtToEquity: 1.58 },
        { period: 'FY25 H1', revenue: 215.1, netIncome: 58.2, eps: 3.80, profitMargin: 27.1, roe: 146.9, debtToEquity: 1.51 },
        { period: 'FY25 H2', revenue: 189.4, netIncome: 49.8, eps: 3.28, profitMargin: 26.3, roe: 148.5, debtToEquity: 1.46 },
      ],
      '5Y': [
        { period: 'FY22', revenue: 394.3, netIncome: 99.8, eps: 6.11, profitMargin: 25.3, roe: 175.5, debtToEquity: 2.36 },
        { period: 'FY23', revenue: 383.3, netIncome: 97.0, eps: 6.13, profitMargin: 25.3, roe: 160.1, debtToEquity: 1.79 },
        { period: 'FY24', revenue: 391.0, netIncome: 104.0, eps: 6.75, profitMargin: 26.6, roe: 145.3, debtToEquity: 1.58 },
        { period: 'FY25', revenue: 404.5, netIncome: 108.0, eps: 7.08, profitMargin: 26.7, roe: 148.5, debtToEquity: 1.46 },
        { period: 'FY26E', revenue: 428.0, netIncome: 115.6, eps: 7.68, profitMargin: 27.0, roe: 151.0, debtToEquity: 1.39 },
      ],
    },
  },
  GOOGL: {
    metrics: {
      profitMargin: 28.4,
      profitMarginDelta: '+3.1%',
      roe: 32.1,
      roeDelta: '+4.6%',
      debtToEquity: 0.09,
      debtToEquityDelta: '-0.02x',
      revenueCagr: '13.9%',
    },
    periods: {
      '1Y': [
        { period: 'Q1 26', revenue: 80.5, netIncome: 23.7, eps: 1.89, profitMargin: 29.4, roe: 29.8, debtToEquity: 0.11 },
        { period: 'Q2 26', revenue: 84.7, netIncome: 23.6, eps: 1.89, profitMargin: 27.9, roe: 30.6, debtToEquity: 0.10 },
        { period: 'Q3 26', revenue: 88.3, netIncome: 26.3, eps: 2.12, profitMargin: 29.8, roe: 31.8, debtToEquity: 0.09 },
        { period: 'Q4 26E', revenue: 96.4, netIncome: 26.8, eps: 2.18, profitMargin: 27.8, roe: 32.1, debtToEquity: 0.09 },
      ],
      '3Y': [
        { period: 'FY24 H1', revenue: 165.2, netIncome: 47.3, eps: 3.78, profitMargin: 28.6, roe: 28.4, debtToEquity: 0.11 },
        { period: 'FY24 H2', revenue: 184.7, netIncome: 53.1, eps: 4.30, profitMargin: 28.7, roe: 30.2, debtToEquity: 0.10 },
        { period: 'FY25 H1', revenue: 181.4, netIncome: 51.8, eps: 4.21, profitMargin: 28.6, roe: 31.4, debtToEquity: 0.09 },
        { period: 'FY25 H2', revenue: 202.9, netIncome: 58.6, eps: 4.78, profitMargin: 28.9, roe: 32.1, debtToEquity: 0.09 },
      ],
      '5Y': [
        { period: 'FY22', revenue: 282.8, netIncome: 60.0, eps: 4.56, profitMargin: 21.2, roe: 23.6, debtToEquity: 0.12 },
        { period: 'FY23', revenue: 307.4, netIncome: 73.8, eps: 5.80, profitMargin: 24.0, roe: 27.4, debtToEquity: 0.11 },
        { period: 'FY24', revenue: 349.9, netIncome: 100.4, eps: 8.08, profitMargin: 28.7, roe: 30.2, debtToEquity: 0.10 },
        { period: 'FY25', revenue: 384.3, netIncome: 110.4, eps: 8.99, profitMargin: 28.7, roe: 32.1, debtToEquity: 0.09 },
        { period: 'FY26E', revenue: 431.0, netIncome: 124.2, eps: 10.15, profitMargin: 28.8, roe: 33.0, debtToEquity: 0.08 },
      ],
    },
  },
  LLY: {
    metrics: {
      profitMargin: 24.8,
      profitMarginDelta: '+5.2%',
      roe: 68.4,
      roeDelta: '+14.1%',
      debtToEquity: 1.82,
      debtToEquityDelta: '-0.24x',
      revenueCagr: '29.4%',
    },
    periods: {
      '1Y': [
        { period: 'Q1 26', revenue: 10.1, netIncome: 2.3, eps: 2.58, profitMargin: 22.8, roe: 59.0, debtToEquity: 2.01 },
        { period: 'Q2 26', revenue: 11.3, netIncome: 2.9, eps: 3.28, profitMargin: 25.7, roe: 63.2, debtToEquity: 1.94 },
        { period: 'Q3 26', revenue: 12.6, netIncome: 3.1, eps: 3.45, profitMargin: 24.6, roe: 66.1, debtToEquity: 1.88 },
        { period: 'Q4 26E', revenue: 14.2, netIncome: 3.6, eps: 4.02, profitMargin: 25.4, roe: 68.4, debtToEquity: 1.82 },
      ],
      '3Y': [
        { period: 'FY24 H1', revenue: 20.1, netIncome: 5.2, eps: 5.76, profitMargin: 25.9, roe: 52.0, debtToEquity: 2.15 },
        { period: 'FY24 H2', revenue: 24.4, netIncome: 5.9, eps: 6.54, profitMargin: 24.2, roe: 58.1, debtToEquity: 2.02 },
        { period: 'FY25 H1', revenue: 26.8, netIncome: 6.7, eps: 7.42, profitMargin: 25.0, roe: 63.8, debtToEquity: 1.91 },
        { period: 'FY25 H2', revenue: 31.4, netIncome: 7.9, eps: 8.80, profitMargin: 25.2, roe: 68.4, debtToEquity: 1.82 },
      ],
      '5Y': [
        { period: 'FY22', revenue: 28.5, netIncome: 6.2, eps: 6.90, profitMargin: 21.8, roe: 59.3, debtToEquity: 1.54 },
        { period: 'FY23', revenue: 34.1, netIncome: 5.2, eps: 5.80, profitMargin: 15.2, roe: 48.2, debtToEquity: 2.34 },
        { period: 'FY24', revenue: 44.5, netIncome: 11.1, eps: 12.30, profitMargin: 24.9, roe: 58.1, debtToEquity: 2.02 },
        { period: 'FY25', revenue: 58.2, netIncome: 14.6, eps: 16.22, profitMargin: 25.1, roe: 68.4, debtToEquity: 1.82 },
        { period: 'FY26E', revenue: 72.4, netIncome: 19.8, eps: 22.10, profitMargin: 27.3, roe: 72.5, debtToEquity: 1.55 },
      ],
    },
  },
};

export const RISK_PROFILES_BY_TICKER = {
  NVDA: {
    overallScore: 54,
    overallSeverity: 'Moderate',
    summary:
      'Strong balance sheet and architectural moat dampen financial and competitive risks, while export restrictions and cyclical capex concentration elevate geopolitical and market volatility vectors.',
    categories: [
      {
        id: 'financial',
        category: 'Financial Risk',
        score: 18,
        severity: 'Low',
        trend: 'Improving',
        description:
          'Net cash balance sheet ($31B+ net liquidity), 0.16x debt-to-equity, and >85% free cash flow conversion insulate against interest rate shocks.',
        mitigant: 'Self-funded R&D and share repurchases from operating cash flow.',
      },
      {
        id: 'market',
        category: 'Market Risk',
        score: 68,
        severity: 'Elevated',
        trend: 'Stable',
        description:
          'High valuation sensitivity to hyperscaler AI CapEx deceleration; 30-day realized volatility (~42%) exceeds broader S&P 500 by 3.1x.',
        mitigant: 'Broadening enterprise & sovereign AI adoption cushions single-buyer pauses.',
      },
      {
        id: 'business',
        category: 'Business Risk',
        score: 52,
        severity: 'Moderate',
        trend: 'Stable',
        description:
          'Top-4 cloud customers account for ~44% of data center revenue; rapid annual product cadence increases execution complexity on CoWoS packaging.',
        mitigant: 'Multi-year supply commitments with TSMC and SK Hynix.',
      },
      {
        id: 'regulatory',
        category: 'Regulatory Risk',
        score: 61,
        severity: 'Elevated',
        trend: 'Rising',
        description:
          'Ongoing US/EU antitrust scrutiny regarding CUDA bundling and NVLink interconnect dominance alongside strict BIS export license compliance.',
        mitigant: 'Dedicated region-compliant SKU architectures.',
      },
      {
        id: 'competitive',
        category: 'Competitive Risk',
        score: 46,
        severity: 'Moderate',
        trend: 'Stable',
        description:
          'Hyperscaler custom silicon (TPU, Trainium, Maia) and AMD MI350 architectures target inference workloads over the medium term.',
        mitigant: 'Full-stack CUDA + NIM software moat and annual Rubin/Blackwell cadence.',
      },
      {
        id: 'geopolitical',
        category: 'Geopolitical Risk',
        score: 79,
        severity: 'High',
        trend: 'Rising',
        description:
          '100% leading-edge logic fabrication concentrated in Taiwan (TSMC) coupled with expanding US-China semiconductor export controls.',
        mitigant: 'Incremental fab diversification toward TSMC Arizona by late 2026.',
      },
    ],
  },
  MSFT: {
    overallScore: 34,
    overallSeverity: 'Low',
    summary:
      'Diversified enterprise software recurring revenues and AAA balance sheet keep overall risk muted; primary watch items are AI CapEx depreciation drag and EU cloud licensing scrutiny.',
    categories: [
      {
        id: 'financial',
        category: 'Financial Risk',
        score: 14,
        severity: 'Low',
        trend: 'Stable',
        description: 'AAA credit rating with $78B+ cash & short-term investments and minimal refinancing risk.',
        mitigant: 'Predictable commercial subscription cash inflows.',
      },
      {
        id: 'market',
        category: 'Market Risk',
        score: 41,
        severity: 'Moderate',
        trend: 'Stable',
        description: 'Multiple compression risk if AI monetization lags $80B+ annual data center CapEx.',
        mitigant: 'Strong core Office 365 & Windows commercial pricing power.',
      },
      {
        id: 'business',
        category: 'Business Risk',
        score: 33,
        severity: 'Low',
        trend: 'Stable',
        description: 'Cybersecurity incident exposure across global enterprise identities and cloud workloads.',
        mitigant: 'Secure Future Initiative governance overhaul.',
      },
      {
        id: 'regulatory',
        category: 'Regulatory Risk',
        score: 54,
        severity: 'Moderate',
        trend: 'Rising',
        description: 'FTC and European Commission inquiries into cloud bundling and OpenAI partnership structure.',
        mitigant: 'Unbundled Teams and sovereign cloud licensing options.',
      },
      {
        id: 'competitive',
        category: 'Competitive Risk',
        score: 36,
        severity: 'Low',
        trend: 'Stable',
        description: 'Intense competition from AWS and Google Cloud on enterprise AI platform adoption.',
        mitigant: 'Deep integration across M365 Copilot and GitHub.',
      },
      {
        id: 'geopolitical',
        category: 'Geopolitical Risk',
        score: 28,
        severity: 'Low',
        trend: 'Stable',
        description: 'Minimal direct China revenue exposure (<2% of total revenue).',
        mitigant: 'Globally distributed Azure availability zones.',
      },
    ],
  },
  GOOGL: {
    overallScore: 49,
    overallSeverity: 'Moderate',
    summary:
      'Zero net debt and cloud margin expansion offset rising regulatory remedy risk from DOJ Search antitrust rulings and generative AI search disruption.',
    categories: [
      { id: 'financial', category: 'Financial Risk', score: 12, severity: 'Low', trend: 'Stable', description: '$93B+ cash balance and 0.09x debt-to-equity provide unmatched balance sheet cushion.', mitigant: 'Substantial internal FCF generation.' },
      { id: 'market', category: 'Market Risk', score: 45, severity: 'Moderate', trend: 'Stable', description: 'Advertising cyclicality tied to retail and SMB marketing budgets.', mitigant: 'YouTube & Cloud diversification.' },
      { id: 'business', category: 'Business Risk', score: 44, severity: 'Moderate', trend: 'Stable', description: 'AI Overviews monetization transition requires balancing ad load and user engagement.', mitigant: 'Higher commercial query intent conversion.' },
      { id: 'regulatory', category: 'Regulatory Risk', score: 78, severity: 'High', trend: 'Rising', description: 'DOJ Search & AdTech antitrust remedies could impact default distribution agreements.', mitigant: 'Multi-year appeals timeline and Chrome/Android standalone strength.' },
      { id: 'competitive', category: 'Competitive Risk', score: 62, severity: 'Elevated', trend: 'Rising', description: 'AI-native search alternatives and OpenAI/Perplexity eroding top-of-funnel habits.', mitigant: 'Gemini integration across 2B+ Android & Chrome endpoints.' },
      { id: 'geopolitical', category: 'Geopolitical Risk', score: 31, severity: 'Low', trend: 'Stable', description: 'Limited physical hardware supply chain exposure compared to semiconductor peers.', mitigant: 'Regional cloud data residency compliance.' },
    ],
  },
};
