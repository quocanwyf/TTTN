import { LockOutlined, UserOutlined } from "@ant-design/icons";
import { Button, Card, Form, Input, Typography, message } from "antd";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { login } from "../api/auth";
import { extractErrorMessage } from "../api/errors";
import { useAuthStore } from "../store/authStore";
import PaperGrain from "../components/PaperGrain";

interface LoginFormValues {
  username: string;
  password: string;
}

export default function LoginPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [loading, setLoading] = useState(false);

  async function onFinish(values: LoginFormValues) {
    setLoading(true);
    try {
      const res = await login(values.username, values.password);
      setSession(res.access_token, res.refresh_token, res.admin);
      navigate("/", { replace: true });
    } catch (err) {
      message.error(extractErrorMessage(err, "Sai tên đăng nhập hoặc mật khẩu"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PaperGrain />
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--color-bg)" }}>
        <Card style={{ width: 380, padding: "16px 0", borderRadius: 24, border: "1px solid var(--color-border)", boxShadow: "var(--shadow-lg)" }}>
          <Typography.Title level={3} style={{ textAlign: "center", fontFamily: "var(--font-heading)", marginBottom: 8 }}>
            Hệ thống <em style={{ fontStyle: "italic", color: "var(--color-sage)" }}>Kiểm soát</em>
          </Typography.Title>
          <Typography.Paragraph type="secondary" style={{ textAlign: "center", marginBottom: 32 }}>
            Đăng nhập quản trị
          </Typography.Paragraph>
        <Form<LoginFormValues> onFinish={onFinish} layout="vertical" requiredMark={false}>
          <Form.Item name="username" rules={[{ required: true, message: "Vui lòng nhập username" }]}>
            <Input prefix={<UserOutlined />} placeholder="Username" autoFocus />
          </Form.Item>
          <Form.Item name="password" rules={[{ required: true, message: "Vui lòng nhập mật khẩu" }]}>
            <Input.Password prefix={<LockOutlined />} placeholder="Mật khẩu" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block loading={loading}>
              Đăng nhập
            </Button>
          </Form.Item>
        </Form>
        <div style={{ textAlign: "center" }}><Link to="/forgot-password">Quên mật khẩu?</Link></div>
        </Card>
      </div>
    </>
  );
}
