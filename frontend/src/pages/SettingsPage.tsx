import { Button, Card, Form, Input, InputNumber, Switch, Typography, message } from "antd";
import { useEffect, useState } from "react";
import { extractErrorMessage } from "../api/errors";
import { listSystemConfigs, updateSystemConfig, type SystemConfigItem } from "../api/systemConfigs";
import { useAuthStore } from "../store/authStore";
import { changePassword } from "../api/auth";

const fields = [
  ["matching_threshold", "Ngưỡng nhận dạng", 0, 1, 0.01],
  ["t_absence_seconds", "Thời gian vắng mặt (giây)", 0.5, 300, 0.5],
  ["cooldown_minutes", "Cooldown AccessLog (phút)", 0, 1440, 0.5],
  ["unknown_retention_days", "Lưu UnknownLog (ngày)", 1, 3650, 1],
  ["unknown_cooldown_seconds", "Cooldown UnknownLog (giây)", 0, 86400, 1],
  ["cohort_z_threshold", "Ngưỡng cohort z-score", 0, 100, 0.1],
] as const;

export default function SettingsPage() {
  const canEdit = useAuthStore((s) => s.admin?.role === "super_admin");
  const [configs, setConfigs] = useState<SystemConfigItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();
  const [passwordForm] = Form.useForm();
  async function load() {
    setLoading(true);
    try { const rows = await listSystemConfigs(); setConfigs(rows); form.setFieldsValue(Object.fromEntries(rows.map((c) => [c.config_key, c.config_key === "cohort_norm_enabled" ? c.config_value === "true" : Number(c.config_value)]))); }
    catch (err) { message.error(extractErrorMessage(err, "Không tải được cấu hình")); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  async function save() {
    try {
      const values = await form.validateFields(); setLoading(true);
      const changed = configs.filter((c) => String(values[c.config_key]).toLowerCase() !== c.config_value.toLowerCase());
      await Promise.all(changed.map((c) => updateSystemConfig(c.config_key, String(values[c.config_key]))));
      message.success(changed.length ? "Đã áp dụng cấu hình mới" : "Cấu hình không thay đổi"); await load();
    } catch (err) { if (err && typeof err === "object" && "errorFields" in err) return; message.error(extractErrorMessage(err, "Không lưu được cấu hình")); setLoading(false); }
  }
  async function savePassword() { try { const v = await passwordForm.validateFields(); await changePassword(v.old_password, v.new_password); passwordForm.resetFields(); message.success("Đã đổi mật khẩu"); } catch (err) { if (err && typeof err === "object" && "errorFields" in err) return; message.error(extractErrorMessage(err, "Không đổi được mật khẩu")); } }
  return <><Card title="Cấu hình nhận dạng và lưu trữ" loading={loading}>
    <Typography.Paragraph type="secondary">Giá trị lưu trong cơ sở dữ liệu và áp dụng cho frame tiếp theo, không cần sửa code hay khởi động lại.</Typography.Paragraph>
    <Form form={form} layout="vertical" style={{ maxWidth: 620 }} disabled={!canEdit}>
      {fields.map(([key, label, min, max, step]) => <Form.Item key={key} name={key} label={label} extra={configs.find((c) => c.config_key === key)?.description} rules={[{ required: true }, { type: "number", min, max }]}><InputNumber min={min} max={max} step={step} style={{ width: "100%" }} /></Form.Item>)}
      <Form.Item name="cohort_norm_enabled" label="Chuẩn hóa điểm theo cohort" valuePropName="checked" extra={configs.find((c) => c.config_key === "cohort_norm_enabled")?.description}><Switch /></Form.Item>
      <Button type="primary" onClick={save} loading={loading} disabled={!canEdit}>Lưu và áp dụng</Button> {!canEdit && <Typography.Text type="secondary">Chỉ Super Admin được thay đổi.</Typography.Text>}
    </Form>
  </Card><Card title="Đổi mật khẩu quản trị" style={{marginTop:16}}><Form form={passwordForm} layout="vertical" style={{maxWidth:620}}><Form.Item name="old_password" label="Mật khẩu hiện tại" rules={[{required:true}]}><Input.Password /></Form.Item><Form.Item name="new_password" label="Mật khẩu mới" rules={[{required:true,min:8}]}><Input.Password /></Form.Item><Button type="primary" onClick={savePassword}>Đổi mật khẩu</Button></Form></Card></>;
}
