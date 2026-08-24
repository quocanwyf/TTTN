import { UploadOutlined } from "@ant-design/icons";
import { Form, Input, Modal, Select, Typography, Upload, message } from "antd";
import type { UploadFile } from "antd/es/upload/interface";
import { useState } from "react";
import { extractErrorMessage } from "../../api/errors";
import { enrollUser } from "../../api/users";
import { useAuthStore } from "../../store/authStore";

const MIN_IMAGES = 5;
const MAX_IMAGES = 8;

interface EnrollmentFormValues {
  user_code: string;
  full_name: string;
  email?: string;
  role: "resident" | "staff" | "contractor";
}

interface EnrollmentModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export default function EnrollmentModal({ open, onClose, onSuccess }: EnrollmentModalProps) {
  const adminRole = useAuthStore((s) => s.admin?.role);
  const [form] = Form.useForm<EnrollmentFormValues>();
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [submitting, setSubmitting] = useState(false);

  function handleClose() {
    form.resetFields();
    setFileList([]);
    onClose();
  }

  async function handleSubmit() {
    const values = await form.validateFields();
    if (fileList.length < MIN_IMAGES || fileList.length > MAX_IMAGES) {
      message.warning(`Cần chọn ${MIN_IMAGES}-${MAX_IMAGES} ảnh (đang chọn ${fileList.length})`);
      return;
    }

    setSubmitting(true);
    try {
      const result = await enrollUser({
        user_code: values.user_code,
        full_name: values.full_name,
        email: values.email,
        role: values.role || "resident",
        images: fileList.map((f) => f.originFileObj as File),
      });
      message.success(`Đăng ký thành công — tạo ${result.embeddings_created} embedding`);
      if (result.rejected_images.length > 0) {
        const list = result.rejected_images.map((r) => `${r.filename}: ${r.reason}`).join("; ");
        message.warning(`Một số ảnh bị từ chối: ${list}`, 6);
      }
      form.resetFields();
      setFileList([]);
      onSuccess();
    } catch (err) {
      message.error(extractErrorMessage(err, "Đăng ký người dùng thất bại"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      title="Đăng ký người dùng mới"
      open={open}
      onCancel={handleClose}
      onOk={handleSubmit}
      okText="Đăng ký"
      confirmLoading={submitting}
      destroyOnHidden
    >
      <Form form={form} layout="vertical" initialValues={{ role: "resident" }}>
        <Form.Item name="user_code" label="Mã số" rules={[{ required: true, max: 30 }]}>
          <Input placeholder="VD: SV001" />
        </Form.Item>
        <Form.Item name="full_name" label="Họ tên" rules={[{ required: true, max: 100 }]}>
          <Input />
        </Form.Item>
        <Form.Item name="email" label="Email (tùy chọn)" rules={[{ type: "email" }]}>
          <Input />
        </Form.Item>
        {adminRole === "super_admin" && (
          <Form.Item name="role" label="Vai trò">
            <Select
              options={[
                { value: "resident", label: "Cư dân/Nhân viên thường" },
                { value: "staff", label: "Staff (Ban quản lý)" },
                { value: "contractor", label: "Contractor (Nhà thầu/Khách VIP)" },
              ]}
            />
          </Form.Item>
        )}
        <Form.Item label={`Ảnh khuôn mặt (${MIN_IMAGES}-${MAX_IMAGES} ảnh, mỗi ảnh 1 khuôn mặt rõ nét)`}>
          <Upload
            listType="picture-card"
            fileList={fileList}
            beforeUpload={() => false}
            onChange={({ fileList: fl }) => setFileList(fl.slice(0, MAX_IMAGES))}
            accept=".jpg,.jpeg,.png"
            multiple
          >
            {fileList.length >= MAX_IMAGES ? null : (
              <div>
                <UploadOutlined />
                <div style={{ marginTop: 8 }}>Chọn ảnh</div>
              </div>
            )}
          </Upload>
          <Typography.Text type="secondary">Đã chọn {fileList.length}/{MAX_IMAGES} ảnh</Typography.Text>
        </Form.Item>
      </Form>
    </Modal>
  );
}
