import { Button, Card, Form, Input, Typography, message } from "antd";
import { useNavigate } from "react-router-dom";
import { changePassword } from "../api/auth";
import { extractErrorMessage } from "../api/errors";
import { useAuthStore } from "../store/authStore";

interface Values { oldPassword: string; newPassword: string; confirmPassword: string }

export default function ChangePasswordPage() {
  const navigate = useNavigate();
  const markPasswordChanged = useAuthStore((s) => s.markPasswordChanged);
  async function submit(values: Values) {
    try {
      await changePassword(values.oldPassword, values.newPassword);
      markPasswordChanged();
      message.success("Đã đổi mật khẩu. Vui lòng đăng nhập lại.");
      useAuthStore.getState().clear();
      navigate("/login", { replace: true });
    } catch (error) { message.error(extractErrorMessage(error, "Không đổi được mật khẩu")); }
  }
  return <div style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
    <Card title="Đổi mật khẩu lần đầu" style={{ width: 420 }}>
      <Typography.Paragraph type="secondary">Tài khoản mới phải đổi mật khẩu tạm trước khi sử dụng hệ thống.</Typography.Paragraph>
      <Form<Values> layout="vertical" onFinish={submit}>
        <Form.Item label="Mật khẩu tạm" name="oldPassword" rules={[{ required: true }]}><Input.Password /></Form.Item>
        <Form.Item label="Mật khẩu mới" name="newPassword" rules={[{ required: true }, { min: 8 }]}><Input.Password /></Form.Item>
        <Form.Item label="Nhập lại mật khẩu mới" name="confirmPassword" dependencies={["newPassword"]} rules={[{ required: true }, ({ getFieldValue }) => ({ validator(_, value) { return value === getFieldValue("newPassword") ? Promise.resolve() : Promise.reject(new Error("Mật khẩu nhập lại không khớp")); } })]}><Input.Password /></Form.Item>
        <Button htmlType="submit" type="primary" block>Đổi mật khẩu</Button>
      </Form>
    </Card>
  </div>;
}
