import {
  CameraOutlined,
  DashboardOutlined,
  IdcardOutlined,
  LogoutOutlined,
  SettingOutlined,
  TeamOutlined,
  WarningOutlined,
  ExperimentOutlined,
  SafetyCertificateOutlined,
} from "@ant-design/icons";
import { Button, Layout, Menu, Space, Typography } from "antd";
import { useMemo } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { logout as logoutApi } from "../api/auth";
import { useAuthStore } from "../store/authStore";
import PaperGrain from "../components/PaperGrain";

const { Header, Sider, Content } = Layout;

const menuItems = [
  { key: "/", icon: <DashboardOutlined />, label: <Link to="/">Dashboard</Link> },
  { key: "/users", icon: <TeamOutlined />, label: <Link to="/users">Người dùng</Link> },
  { key: "/enrollment-requests", icon: <TeamOutlined />, label: <Link to="/enrollment-requests">Duyệt Yêu cầu</Link> },
  { key: "/visitors", icon: <IdcardOutlined />, label: <Link to="/visitors">Khách vãng lai</Link> },
  { key: "/access-logs", icon: <IdcardOutlined />, label: <Link to="/access-logs">Lịch sử ra/vào</Link> },
  { key: "/unknown-logs", icon: <WarningOutlined />, label: <Link to="/unknown-logs">Unknown Log</Link> },
  { key: "/cameras", icon: <CameraOutlined />, label: <Link to="/cameras">Camera</Link> },
  { key: "/settings", icon: <SettingOutlined />, label: <Link to="/settings">Cấu hình hệ thống</Link> },
  { key: "/evaluations", icon: <ExperimentOutlined />, label: <Link to="/evaluations">Đánh giá mô hình</Link> },
];

export default function AppLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const admin = useAuthStore((s) => s.admin);
  const refreshToken = useAuthStore((s) => s.refreshToken);
  const clear = useAuthStore((s) => s.clear);
  const visibleMenuItems = useMemo(() => admin?.role === "super_admin" ? [...menuItems, { key: "/admins", icon: <SafetyCertificateOutlined />, label: <Link to="/admins">Quản trị viên</Link> }] : menuItems, [admin?.role]);

  const selectedKey = useMemo(() => {
    const match = visibleMenuItems.find((item) => item.key !== "/" && location.pathname.startsWith(item.key));
    return match ? match.key : "/";
  }, [location.pathname, visibleMenuItems]);

  async function handleLogout() {
    try {
      if (refreshToken) await logoutApi(refreshToken);
    } catch {
      // best-effort — dù API lỗi vẫn xóa session phía client
    } finally {
      clear();
      navigate("/login", { replace: true });
    }
  }

  return (
    <>
      <PaperGrain />
      <Layout style={{ minHeight: "100vh" }}>
        <Sider breakpoint="lg" collapsedWidth="0">
          <div style={{ color: "#c8d4c9", textAlign: "center", padding: "24px 16px", fontFamily: "var(--font-heading)", fontStyle: "italic", fontSize: 22, fontWeight: 600, borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
            TTTN Access Control
          </div>
          <Menu theme="dark" mode="inline" selectedKeys={[selectedKey]} items={visibleMenuItems} />
        </Sider>
        <Layout>
          <Header style={{ background: "transparent", padding: "0 24px", display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "1px solid var(--color-border)" }}>
            <span>Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt</span>
            <Space>
              <Typography.Text>
                {admin?.full_name} ({admin?.role === "super_admin" ? "Super Admin" : "Staff"})
              </Typography.Text>
              <Button icon={<LogoutOutlined />} onClick={handleLogout} style={{ borderRadius: 9999 }}>
                Đăng xuất
              </Button>
            </Space>
          </Header>
          <Content style={{ margin: 16 }}>
            <Outlet />
          </Content>
        </Layout>
      </Layout>
    </>
  );
}
