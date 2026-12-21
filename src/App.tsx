/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { WorkspaceThemeProvider } from './context/WorkspaceTheme';

import { DashboardLayout } from './layouts/DashboardLayout';

// Lazy-loaded pages for code splitting (using named exports)
const LoginPage = lazy(() => import('./pages/LoginPage').then(m => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/RegisterPage').then(m => ({ default: m.RegisterPage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then(m => ({ default: m.DashboardPage })));
const DatasetsPage = lazy(() => import('./pages/DatasetsPage').then(m => ({ default: m.DatasetsPage })));
const DatasetDetailPage = lazy(() => import('./pages/DatasetDetailPage').then(m => ({ default: m.DatasetDetailPage })));
const AnalysisPage = lazy(() => import('./pages/AnalysisPage').then(m => ({ default: m.AnalysisPage })));
const AnalysisSetupPage = lazy(() => import('./pages/AnalysisSetupPage').then(m => ({ default: m.AnalysisSetupPage })));
const LeakageAnalysisPage = lazy(() => import('./pages/LeakageAnalysisPage').then(m => ({ default: m.LeakageAnalysisPage })));
const RemediationCenterPage = lazy(() => import('./pages/RemediationCenterPage').then(m => ({ default: m.RemediationCenterPage })));
const ImpactAnalysisPage = lazy(() => import('./pages/ImpactAnalysisPage').then(m => ({ default: m.ImpactAnalysisPage })));
const ModelIntegrityPage = lazy(() => import('./pages/ModelIntegrityPage').then(m => ({ default: m.ModelIntegrityPage })));
const InferenceProvenancePage = lazy(() => import('./pages/InferenceProvenancePage').then(m => ({ default: m.InferenceProvenancePage })));
const ModelEvaluationPage = lazy(() => import('./pages/ModelEvaluationPage').then(m => ({ default: m.ModelEvaluationPage })));
const DistributionShiftPage = lazy(() => import('./pages/DistributionShiftPage').then(m => ({ default: m.DistributionShiftPage })));
const PartitionDistributionPage = lazy(() => import('./pages/PartitionDistributionPage').then(m => ({ default: m.PartitionDistributionPage })));
const ReportsPage = lazy(() => import('./pages/ReportsPage').then(m => ({ default: m.ReportsPage })));
const ReportDetailPage = lazy(() => import('./pages/ReportDetailPage').then(m => ({ default: m.ReportDetailPage })));
const AccountPage = lazy(() => import('./pages/AccountPage').then(m => ({ default: m.AccountPage })));

// Loading fallback for lazy components
const PageLoader = () => (
  <div className="p-8 text-sm text-[var(--muted)]" role="status">Loading page…</div>
);

// Protected Route Guard (redirects unauthenticated users to /login)
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <div className="p-8 text-sm text-[var(--muted)]" role="status">Checking session…</div>;
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

// Public Only Route Guard (redirects authenticated users to /dashboard)
const PublicOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <div className="p-8 text-sm text-[var(--muted)]" role="status">Checking session…</div>;
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
};

// Wrapper to add Suspense boundary for lazy-loaded pages
const WithSuspense: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Suspense fallback={<PageLoader />}>{children}</Suspense>
);

export default function App() {
  return (
    <WorkspaceThemeProvider>
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Auth Routes */}
            <Route
              path="/login"
              element={
                <PublicOnlyRoute>
                  <WithSuspense><LoginPage /></WithSuspense>
                </PublicOnlyRoute>
              }
            />
            <Route
              path="/register"
              element={
                <PublicOnlyRoute>
                  <WithSuspense><RegisterPage /></WithSuspense>
                </PublicOnlyRoute>
              }
            />

            {/* Protected Console Routes within DashboardLayout */}
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<WithSuspense><DashboardPage /></WithSuspense>} />
              <Route path="datasets" element={<WithSuspense><DatasetsPage /></WithSuspense>} />
              <Route path="datasets/:id" element={<WithSuspense><DatasetDetailPage /></WithSuspense>} />
              <Route path="analysis-setup/:id" element={<WithSuspense><AnalysisSetupPage /></WithSuspense>} />
              <Route path="analysis/:id" element={<WithSuspense><AnalysisPage /></WithSuspense>} />
              <Route path="leakage-analysis/:id" element={<WithSuspense><LeakageAnalysisPage /></WithSuspense>} />
              <Route path="repair/:id" element={<WithSuspense><RemediationCenterPage /></WithSuspense>} />
              <Route path="remediation/:id" element={<WithSuspense><RemediationCenterPage /></WithSuspense>} />
              <Route path="impact-analysis" element={<WithSuspense><ImpactAnalysisPage /></WithSuspense>} />
              <Route path="model-integrity" element={<WithSuspense><ModelIntegrityPage /></WithSuspense>} />
              <Route path="inference-provenance" element={<WithSuspense><InferenceProvenancePage /></WithSuspense>} />
              <Route path="model-evaluation" element={<WithSuspense><ModelEvaluationPage /></WithSuspense>} />
              <Route path="distribution-shift" element={<WithSuspense><DistributionShiftPage /></WithSuspense>} />
              <Route path="distribution-analysis" element={<WithSuspense><PartitionDistributionPage /></WithSuspense>} />
              <Route path="reports" element={<WithSuspense><ReportsPage /></WithSuspense>} />
              <Route path="reports/:id" element={<WithSuspense><ReportDetailPage /></WithSuspense>} />
              <Route path="account" element={<WithSuspense><AccountPage /></WithSuspense>} />
            </Route>

            {/* Catch-all redirect */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
    </WorkspaceThemeProvider>
  );
}
