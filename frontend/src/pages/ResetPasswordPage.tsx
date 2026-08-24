import { Button, Card, Form, Input, message } from "antd";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { resetPassword } from "../api/auth";
import { extractErrorMessage } from "../api/errors";
import PaperGrain from "../components/PaperGrain";

interface Values { password: string; confirmation: string }

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") ?? "";

  async function submit(values: Values) {
    if (!token) { message.error("Liên kết đặt lại mật khẩu không hợp lệ"); return; }
    try {
      await resetPassword(token, values.password);
      message.success("Đặt lại mật khẩu thành công");
      navigate("/login", {replace:true});
    } catch (error) {
      message.error(extractErrorMessage(error, "Liên kết không hợp lệ hoặc đã hết hạn"));
    }
  }

  return <><PaperGrain /><div style={{minHeight:"100vh",display:"flex",alignItems:"center",justifyContent:"center",background:"var(--color-bg)"}}>
    <Card title="Đặt lại mật khẩu" style={{width:420,borderRadius:24}}>
      <Form<Values> onFinish={submit} layout="vertical">
        <Form.Item name="password" label="Mật khẩu mới" rules={[{required:true,min:8}]}><Input.Password autoFocus /></Form.Item>
        <Form.Item name="confirmation" label="Nhập lại mật khẩu" dependencies={["password"]} rules={[{required:true},({getFieldValue})=>({validator(_,value){return value===getFieldValue("password")?Promise.resolve():Promise.reject(new Error("Mật khẩu nhập lại không khớp"));}})]}><Input.Password /></Form.Item>
        <Button type="primary" htmlType="submit" block disabled={!token}>Đặt lại mật khẩu</Button>
      </Form>
      <div style={{marginTop:16,textAlign:"center"}}><Link to="/login">Quay lại đăng nhập</Link></div>
    </Card>
  </div></>;
}
