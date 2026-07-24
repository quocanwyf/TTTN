import { ConfigProvider } from "antd";
import viVN from "antd/locale/vi_VN";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import RequireAuth from "./components/RequireAuth";
import AppLayout from "./layouts/AppLayout";
import AccessLogsPage from "./pages/AccessLogsPage";
import CamerasPage from "./pages/CamerasPage";
import DashboardPage from "./pages/DashboardPage";
import EvaluationsPage from "./pages/EvaluationsPage";
import LoginPage from "./pages/LoginPage";
import SettingsPage from "./pages/SettingsPage";
import UnknownLogsPage from "./pages/UnknownLogsPage";
import UsersPage from "./pages/UsersPage";

function App() {
  return (
    <ConfigProvider locale={viVN}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<RequireAuth />}>
            <Route element={<AppLayout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/access-logs" element={<AccessLogsPage />} />
              <Route path="/unknown-logs" element={<UnknownLogsPage />} />
              <Route path="/cameras" element={<CamerasPage />} />
              <Route path="/evaluations" element={<EvaluationsPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
