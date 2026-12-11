import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { LoadingState } from '@/components/common/LoadingState';
import { useApp } from '@/context/AppContext';

export function ProtectedRoute({ children }) {
  const { isAuthenticated, authLoading } = useApp();
  const location = useLocation();

  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#09090b] p-6">
        <div className="w-full max-w-md">
          <LoadingState variant="spinner" label="Verifying authenticated session..." />
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
