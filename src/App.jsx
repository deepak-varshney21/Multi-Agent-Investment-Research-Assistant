import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from '@/context/AppContext';
import { DashboardLayout } from '@/layouts/DashboardLayout';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { ToastContainer } from '@/components/common/ToastContainer';
import Login from '@/pages/Login';
import Register from '@/pages/Register';
import Dashboard from '@/pages/Dashboard';
import NewResearch from '@/pages/NewResearch';
import ResearchHistory from '@/pages/ResearchHistory';
import ResearchReport from '@/pages/ResearchReport';
import Watchlist from '@/pages/Watchlist';
import FinancialAnalysis from '@/pages/FinancialAnalysis';
import RiskAnalysis from '@/pages/RiskAnalysis';
import PortfolioAnalysis from '@/pages/PortfolioAnalysis';
import AgentMonitoring from '@/pages/AgentMonitoring';
import LLMStatus from '@/pages/LLMStatus';
import Settings from '@/pages/Settings';

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/" element={<Dashboard />} />
            <Route path="/research/new" element={<NewResearch />} />
            <Route path="/research/history" element={<ResearchHistory />} />
            <Route path="/research/report/:researchId" element={<ResearchReport />} />
            <Route path="/watchlist" element={<Watchlist />} />
            <Route path="/analytics/financial" element={<FinancialAnalysis />} />
            <Route path="/analytics/risk" element={<RiskAnalysis />} />
            <Route path="/analytics/portfolio" element={<PortfolioAnalysis />} />
            <Route path="/system/agents" element={<AgentMonitoring />} />
            <Route path="/system/llm" element={<LLMStatus />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
        <ToastContainer />
      </BrowserRouter>
    </AppProvider>
  );
}
