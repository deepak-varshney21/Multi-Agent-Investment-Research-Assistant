import '@testing-library/jest-dom/vitest';

// Mock ResizeObserver for Recharts / Radix components in jsdom
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};
