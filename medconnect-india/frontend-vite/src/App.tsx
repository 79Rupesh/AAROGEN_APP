import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";

// Keep portal imports behind the existing role guards.
const PatientPortal = lazy(() =>
  import("@/pages/patient/PatientPortal").then((module) => ({ default: module.PatientPortal })),
);
const DoctorPortal = lazy(() =>
  import("@/pages/doctor/DoctorPortal").then((module) => ({ default: module.DoctorPortal })),
);
const LabPortal = lazy(() =>
  import("@/pages/lab/LabPortal").then((module) => ({ default: module.LabPortal })),
);
const AdminPortal = lazy(() =>
  import("@/pages/admin/AdminPortal").then((module) => ({ default: module.AdminPortal })),
);

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route
        path="/patient/*"
        element={
          <ProtectedRoute portal="patient">
            <Suspense fallback={<p role="status">Loading workspace…</p>}>
              <PatientPortal />
            </Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="/doctor/*"
        element={
          <ProtectedRoute portal="doctor">
            <Suspense fallback={<p role="status">Loading workspace…</p>}>
              <DoctorPortal />
            </Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="/lab/*"
        element={
          <ProtectedRoute portal="lab">
            <Suspense fallback={<p role="status">Loading workspace…</p>}>
              <LabPortal />
            </Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/*"
        element={
          <ProtectedRoute portal="admin">
            <Suspense fallback={<p role="status">Loading workspace…</p>}>
              <AdminPortal />
            </Suspense>
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}
