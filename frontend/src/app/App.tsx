import { Navigate, Route, Routes } from "react-router-dom";
import { DashboardPage } from "pages/DashboardPage";
import { NewSessionPage } from "pages/NewSessionPage";
import { SettingsPage } from "pages/SettingsPage";
import { SessionDetailsPage } from "pages/SessionDetailsPage";

export function App() {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/settings" element={<SettingsPage />} />
      <Route path="/sessions/new" element={<NewSessionPage />} />
      <Route path="/sessions/:id" element={<SessionDetailsPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
