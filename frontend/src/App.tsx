import { ConfigProvider } from "antd";
import viVN from "antd/locale/vi_VN";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import RequireAuth from "./components/RequireAuth";
import AppLayout from "./layouts/AppLayout";
import AccessLogsPage from "./pages/AccessLogsPage";
import CamerasPage from "./pages/CamerasPage";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import SettingsPage from "./pages/SettingsPage";
import UnknownLogsPage from "./pages/UnknownLogsPage";
import UsersPage from "./pages/UsersPage";
import SelfServicePage from "./pages/SelfServicePage";
import EnrollmentRequestsPage from "./pages/EnrollmentRequestsPage";
import VisitorManagementPage from "./pages/visitors/VisitorManagementPage";
import EvaluationsPage from "./pages/EvaluationsPage";
import AdminsPage from "./pages/AdminsPage";
import ChangePasswordPage from "./pages/ChangePasswordPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";

const botanicalTheme = {
  token: {
    colorPrimary:        '#2D3A31',
    colorLink:           '#8C9A84',
    colorSuccess:        '#8C9A84',
    colorWarning:        '#C27B66',
    colorError:          '#c0392b',
    colorInfo:           '#8C9A84',
    colorText:           '#2D3A31',
    colorTextSecondary:  '#6B7A6E',
    colorTextTertiary:   '#9aaa9d',
    colorBgBase:         '#F9F8F4',
    colorBgContainer:    '#FFFFFF',
    colorBgLayout:       '#F9F8F4',
    colorBgElevated:     '#FFFFFF',
    colorBgSpotlight:    '#F2F0EB',
    colorBorder:         '#E6E2DA',
    colorBorderSecondary:'#EDE9E2',
    borderRadius:         8,
    borderRadiusLG:      16,
    borderRadiusXS:       4,
    fontFamily:          "'Source Sans 3', system-ui, sans-serif",
    fontSize:            15,
    fontSizeLG:          16,
    fontSizeXL:          18,
    fontSizeHeading1:    36,
    fontSizeHeading2:    28,
    fontSizeHeading3:    22,
    fontWeightStrong:    600,
    padding:             16,
    paddingLG:           24,
    paddingXL:           32,
    marginLG:            24,
    boxShadow:           '0 4px 6px -1px rgba(45,58,49,0.05)',
    boxShadowSecondary:  '0 10px 15px -3px rgba(45,58,49,0.05)',
    motionDurationSlow:  '0.5s',
    motionDurationMid:   '0.3s',
    motionDurationFast:  '0.15s',
    motionEaseOut:       'cubic-bezier(0.12, 0, 0.39, 0)',
  },
  components: {
    Layout: { siderBg: '#2D3A31', headerBg: '#F9F8F4', triggerBg: '#3d4e41' },
    Menu: { darkItemBg: '#2D3A31', darkItemColor: '#c8d4c9', darkItemHoverBg: '#3d4e41', darkItemSelectedBg: '#8C9A84', darkItemSelectedColor: '#FFFFFF', itemBorderRadius: 8 },
    Button: { borderRadius: 9999, primaryColor: '#FFFFFF', defaultBg: 'transparent', defaultBorderColor: '#8C9A84', defaultColor: '#8C9A84', fontWeight: 500 },
    Card: { borderRadius: 24, boxShadow: '0 4px 6px -1px rgba(45,58,49,0.05)', headerBg: 'transparent' },
    Input: { borderRadius: 8, activeBorderColor: '#8C9A84', hoverBorderColor: '#8C9A84', activeShadow: '0 0 0 2px rgba(140,154,132,0.15)' },
    Select: { borderRadius: 8 },
    Table: { headerBg: '#F2F0EB', rowHoverBg: '#F9F8F4', borderColor: '#E6E2DA' },
    Tag: { borderRadius: 9999, defaultBg: '#F2F0EB', defaultColor: '#6B7A6E' },
  },
};

function App() {
  return (
    <ConfigProvider theme={botanicalTheme} locale={viVN}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/self-service" element={<SelfServicePage />} />
          <Route element={<RequireAuth />}>
            <Route path="/change-password" element={<ChangePasswordPage />} />
            <Route element={<AppLayout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/enrollment-requests" element={<EnrollmentRequestsPage />} />
              <Route path="/visitors" element={<VisitorManagementPage />} />
              <Route path="/access-logs" element={<AccessLogsPage />} />
              <Route path="/unknown-logs" element={<UnknownLogsPage />} />
              <Route path="/cameras" element={<CamerasPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/evaluations" element={<EvaluationsPage />} />
              <Route path="/admins" element={<AdminsPage />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
