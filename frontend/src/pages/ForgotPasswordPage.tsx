import { Button, Card, Form, Input, Typography, message } from "antd";
import { Link } from "react-router-dom";
import { forgotPassword } from "../api/auth";
import { extractErrorMessage } from "../api/errors";
import PaperGrain from "../components/PaperGrain";

export default function ForgotPasswordPage() {
  async function submit(values: { email: string }) {
    try {
      await forgotPassword(values.email);
      message.success("Nếu email tồn tại, hướng dẫn đặt lại mật khẩu đã được gửi.");
    } catch (error) {
      message.error(extractErrorMessage(error, "Không gửi được yêu cầu đặt lại mật khẩu"));
    }
  }

  return <><PaperGrain /><div style={{minHeight:"100vh",display:"flex",alignItems:"center",justifyContent:"center",background:"var(--color-bg)"}}>
    <Card title="Quên mật khẩu" style={{width:420,borderRadius:24}}>
      <Typography.Paragraph type="secondary">Nhập email quản trị. Hệ thống luôn trả cùng một thông báo để bảo vệ thông tin tài khoản.</Typography.Paragraph>
      <Form onFinish={submit} layout="vertical">
        <Form.Item name="email" label="Email" rules={[{required:true,type:"email"}]}><Input autoFocus /></Form.Item>
        <Button type="primary" htmlType="submit" block>Gửi hướng dẫn</Button>
      </Form>
      <div style={{marginTop:16,textAlign:"center"}}><Link to="/login">Quay lại đăng nhập</Link></div>
    </Card>
  </div></>;
}
