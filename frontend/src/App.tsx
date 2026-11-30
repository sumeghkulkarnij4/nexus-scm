import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { AuthProvider, useAuth } from '@/hooks/useAuth';
import { ThemeProvider } from '@/hooks/useTheme';
import { ToastProvider } from '@/components/ui/Primitives';
import { AppShell } from '@/layouts/AppShell';
import { LoginPage } from '@/pages/LoginPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { ForecastingPage } from '@/pages/ForecastingPage';
import { InventoryPage } from '@/pages/InventoryPage';
import { WarehousesPage } from '@/pages/WarehousesPage';
import { SuppliersPage } from '@/pages/SuppliersPage';
import { TransportationPage } from '@/pages/TransportationPage';
import { RiskMonitoringPage } from '@/pages/RiskMonitoringPage';
import { InsightsPage } from '@/pages/InsightsPage';
import { ReportsPage } from '@/pages/ReportsPage';
import { SettingsPage } from '@/pages/SettingsPage';

const AppRoutes: React.FC = () => {
  const { user, loading } = useAuth();
  const [dateRangeDays, setDateRangeDays] = useState(90);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-nexus-bg text-xs text-nexus-muted">
        Initializing NEXUS SCM...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <Routes>
      <Route element={<AppShell dateRangeDays={dateRangeDays} onDateRangeChange={setDateRangeDays} />}>
        <Route path="/" element={<DashboardPage dateRangeDays={dateRangeDays} />} />
        <Route path="/forecasting" element={<ForecastingPage />} />
        <Route path="/inventory" element={<InventoryPage />} />
        <Route path="/warehouses" element={<WarehousesPage />} />
        <Route path="/suppliers" element={<SuppliersPage />} />
        <Route path="/transportation" element={<TransportationPage />} />
        <Route path="/risk-monitoring" element={<RiskMonitoringPage />} />
        <Route path="/insights" element={<InsightsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
};

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <BrowserRouter>
              <AppRoutes />
            </BrowserRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    </MotionConfig>
  );
}

export default App;
