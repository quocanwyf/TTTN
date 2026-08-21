import { UploadOutlined } from "@ant-design/icons";
import { DatePicker, Form, Input, Modal, Typography, Upload, message, Select } from "antd";
import type { UploadFile } from "antd/es/upload/interface";
import { useState, useEffect } from "react";
import { extractErrorMessage } from "../../api/errors";
import { enrollVisitor } from "../../api/visitors";
import { listUsers } from "../../api/users";
import dayjs from "dayjs";

const MIN_IMAGES = 1;
const MAX_IMAGES = 5;

interface FormValues {
  full_name: string;
  phone?: string;
  host_user_id: number;
  valid_date_range: [dayjs.Dayjs, dayjs.Dayjs];
}

interface Props {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export default function VisitorEnrollModal({ open, onClose, onSuccess }: Props) {
  const [form] = Form.useForm<FormValues>();
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [users, setUsers] = useState<{ label: string; value: number }[]>([]);

  useEffect(() => {
    if (open) {
      listUsers({ limit: 100, is_active: true }).then(res => {
        setUsers(res.data
          .filter(u => u.role === "resident" || u.role === "staff")
          .map(u => ({ label: u.full_name + " - " + u.user_code, value: u.user_id })));
      }).catch(() => {});
    }
  }, [open]);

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
      const [from, until] = values.valid_date_range;
      const result = await enrollVisitor({
        full_name: values.full_name,
        phone: values.phone,
        host_user_id: values.host_user_id,
        valid_from: from.toISOString(),
        valid_until: until.toISOString(),
        images: fileList.map((f) => f.originFileObj as File),
      });
      message.success(`Đăng ký khách thành công — tạo ${result.embeddings_created} embedding`);
      if (result.rejected_images.length > 0) {
        const list = result.rejected_images.map((r: any) => `${r.filename}: ${r.reason}`).join("; ");
        message.warning(`Một số ảnh bị từ chối: ${list}`, 6);
      }
      form.resetFields();
      setFileList([]);
      onSuccess();
    } catch (err) {
      message.error(extractErrorMessage(err, "Đăng ký khách thất bại"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      title="Đăng ký khách vãng lai"
      open={open}
      onCancel={handleClose}
      onOk={handleSubmit}
      okText="Lưu Khách"
      confirmLoading={submitting}
      destroyOnHidden
    >
      <Form form={form} layout="vertical" initialValues={{ valid_date_range: [dayjs(), dayjs().add(1, 'day')] }}>
        <Form.Item name="full_name" label="Họ tên khách" rules={[{ required: true, max: 100 }]}>
          <Input />
        </Form.Item>
        <Form.Item name="phone" label="Số điện thoại" rules={[{ max: 20 }]}>
          <Input />
        </Form.Item>
        <Form.Item name="host_user_id" label="Người bảo lãnh (Cư dân/Nhân viên)" rules={[{ required: true, message: "Vui lòng chọn người bảo lãnh" }]}>
          <Select
            showSearch
            placeholder="Chọn người bảo lãnh"
            options={users}
            filterOption={(input, option) =>
              (option?.label ?? "").toLowerCase().includes(input.toLowerCase())
            }
          />
        </Form.Item>
        <Form.Item name="valid_date_range" label="Thời hạn truy cập" rules={[{ required: true }]}>
          <DatePicker.RangePicker showTime format="DD/MM/YYYY HH:mm" style={{ width: "100%" }} />
        </Form.Item>
        <Form.Item label={`Ảnh khuôn mặt (${MIN_IMAGES}-${MAX_IMAGES} ảnh)`}>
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
