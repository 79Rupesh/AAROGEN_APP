import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { PatientPortal } from "@/pages/patient/PatientPortal";
import { DoctorPortal } from "@/pages/doctor/DoctorPortal";
import { LabPortal } from "@/pages/lab/LabPortal";
import { AdminPortal } from "@/pages/admin/AdminPortal";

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
            <PatientPortal />
          </ProtectedRoute>
        }
      />
      <Route
        path="/doctor/*"
        element={
          <ProtectedRoute portal="doctor">
            <DoctorPortal />
          </ProtectedRoute>
        }
      />
      <Route
        path="/lab/*"
        element={
          <ProtectedRoute portal="lab">
            <LabPortal />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/*"
        element={
          <ProtectedRoute portal="admin">
            <AdminPortal />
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
