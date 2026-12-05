import { Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { RequireRole } from "../components/RequireRole";
import { AppLayout } from "../layouts/AppLayout";
import { AuditLogsPage } from "../pages/AuditLogsPage";
import { ClearancePage } from "../pages/ClearancePage";
import { ClearanceSlipPage } from "../pages/ClearanceSlipPage";
import { DashboardPage } from "../pages/DashboardPage";
import { HelpPage } from "../pages/HelpPage";
import { ImportHistoryPage } from "../pages/ImportHistoryPage";
import { ImportManagementPage } from "../pages/ImportManagementPage";
import { MyClearancePage } from "../pages/MyClearancePage";
import { LoginPage } from "../pages/LoginPage";
import { OfficesPage } from "../pages/OfficesPage";
import { ProfilePage } from "../pages/ProfilePage";
import { RejectedRecordsPage } from "../pages/RejectedRecordsPage";
import { ReportsPage } from "../pages/ReportsPage";
import { SettingsPage } from "../pages/SettingsPage";
import { SetupStatusPage } from "../pages/SetupStatusPage";
import { UnauthorizedPage } from "../pages/UnauthorizedPage";
import { StudentsPage } from "../pages/StudentsPage";
import { UsersPage } from "../pages/UsersPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LoginPage />} />
      <Route path="/setup" element={<SetupStatusPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />
      <Route path="/account" element={<Navigate to="/dashboard" replace />} />
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/help" element={<HelpPage />} />
        <Route
          path="/users"
          element={
            <RequireRole roles={["ADMIN"]}>
              <UsersPage />
            </RequireRole>
          }
        />
        <Route
          path="/offices"
          element={
            <RequireRole roles={["ADMIN"]}>
              <OfficesPage />
            </RequireRole>
          }
        />
        <Route
          path="/students"
          element={
            <RequireRole roles={["ADMIN"]}>
              <StudentsPage />
            </RequireRole>
          }
        />
        <Route
          path="/clearance"
          element={
            <RequireRole roles={["ADMIN"]}>
              <ClearancePage />
            </RequireRole>
          }
        />
        <Route
          path="/imports"
          element={
            <RequireRole roles={["ADMIN"]}>
              <ImportManagementPage />
            </RequireRole>
          }
        />
        <Route
          path="/import-history"
          element={
            <RequireRole roles={["ADMIN"]}>
              <ImportHistoryPage />
            </RequireRole>
          }
        />
        <Route
          path="/rejected"
          element={
            <RequireRole roles={["ADMIN"]}>
              <RejectedRecordsPage />
            </RequireRole>
          }
        />
        <Route
          path="/audit-logs"
          element={
            <RequireRole roles={["ADMIN"]}>
              <AuditLogsPage />
            </RequireRole>
          }
        />
        <Route
          path="/settings"
          element={
            <RequireRole roles={["ADMIN"]}>
              <SettingsPage />
            </RequireRole>
          }
        />
        <Route
          path="/reports"
          element={
            <RequireRole roles={["ADMIN", "STAFF"]}>
              <ReportsPage />
            </RequireRole>
          }
        />
        <Route
          path="/student-records"
          element={
            <RequireRole roles={["STAFF"]}>
              <StudentsPage />
            </RequireRole>
          }
        />
        <Route
          path="/office-clearance"
          element={
            <RequireRole roles={["STAFF"]}>
              <ClearancePage />
            </RequireRole>
          }
        />
        <Route
          path="/import-records"
          element={
            <RequireRole roles={["STAFF"]}>
              <ImportManagementPage />
            </RequireRole>
          }
        />
        <Route
          path="/my-clearance"
          element={
            <RequireRole roles={["STUDENT"]}>
              <MyClearancePage />
            </RequireRole>
          }
        />
        <Route
          path="/clearance-slip"
          element={
            <RequireRole roles={["STUDENT"]}>
              <ClearanceSlipPage />
            </RequireRole>
          }
        />
      </Route>
    </Routes>
  );
}
