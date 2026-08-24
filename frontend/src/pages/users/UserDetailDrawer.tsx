import { DeleteOutlined, UploadOutlined } from "@ant-design/icons";
import { Button, Descriptions, Drawer, Form, Input, List, Popconfirm, Select, Space, Tag, Typography, Upload, message } from "antd";
import type { UploadFile } from "antd/es/upload/interface";
import { useEffect, useState } from "react";
import { extractErrorMessage } from "../../api/errors";
import type { UserDetail } from "../../api/types";
import { addEmbeddings, deleteEmbedding, getUser, restoreUser, softDeleteUser, updateUser } from "../../api/users";
import { useAuthStore } from "../../store/authStore";

interface UserDetailDrawerProps {
  userId: number | null;
  onClose: () => void;
  onChanged: () => void;
}

interface EditFormValues {
  full_name: string;
  email?: string;
  role: "resident" | "staff" | "contractor";
}

export default function UserDetailDrawer({ userId, onClose, onChanged }: UserDetailDrawerProps) {
  const [form] = Form.useForm<EditFormValues>();
  const [detail, setDetail] = useState<UserDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [newImages, setNewImages] = useState<UploadFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const role = useAuthStore((s) => s.admin?.role);

  async function fetchDetail(id: number) {
    setLoading(true);
    try {
      const data = await getUser(id);
      setDetail(data);
      form.setFieldsValue({ full_name: data.full_name, email: data.email ?? undefined, role: data.role });
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được thông tin người dùng"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (userId != null) {
      fetchDetail(userId);
    } else {
      setDetail(null);
      setNewImages([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  async function handleSave() {
    if (!detail) return;
    const values = await form.validateFields();
    setSaving(true);
    try {
      await updateUser(detail.user_id, { full_name: values.full_name, email: values.email, role: values.role });
      message.success("Cập nhật thành công");
      await fetchDetail(detail.user_id);
      onChanged();
    } catch (err) {
      message.error(extractErrorMessage(err, "Cập nhật thất bại"));
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteEmbedding(embeddingId: number) {
    if (!detail) return;
    try {
      await deleteEmbedding(detail.user_id, embeddingId);
      message.success("Đã xóa embedding");
      await fetchDetail(detail.user_id);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không thể xóa embedding"));
    }
  }

  async function handleAddEmbeddings() {
    if (!detail || newImages.length === 0) return;
    setUploading(true);
    try {
      const result = await addEmbeddings(
        detail.user_id,
        newImages.map((f) => f.originFileObj as File),
      );
      message.success(`Đã thêm ${result.embeddings_created} embedding`);
      if (result.rejected_images.length > 0) {
        const list = result.rejected_images.map((r) => `${r.filename}: ${r.reason}`).join("; ");
        message.warning(`Một số ảnh bị từ chối: ${list}`, 6);
      }
      setNewImages([]);
      await fetchDetail(detail.user_id);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không thể thêm ảnh"));
    } finally {
      setUploading(false);
    }
  }

  async function handleSoftDelete() {
    if (!detail) return;
    try {
      await softDeleteUser(detail.user_id);
      message.success("Đã vô hiệu hóa người dùng");
      await fetchDetail(detail.user_id);
      onChanged();
    } catch (err) {
      message.error(extractErrorMessage(err, "Không thể vô hiệu hóa"));
    }
  }

  async function handleRestore() {
    if (!detail) return;
    try {
      await restoreUser(detail.user_id);
      message.success("Đã khôi phục người dùng");
      await fetchDetail(detail.user_id);
      onChanged();
    } catch (err) {
      message.error(extractErrorMessage(err, "Không thể khôi phục"));
    }
  }

  return (
    <Drawer
      title={detail ? `${detail.user_code} — ${detail.full_name}` : "Chi tiết người dùng"}
      open={userId != null}
      onClose={onClose}
      width={480}
      loading={loading}
      destroyOnHidden
    >
      {detail && (
        <>
          <Descriptions column={1} size="small" style={{ marginBottom: 16 }}>
            <Descriptions.Item label="Trạng thái">
              <Tag color={detail.is_active ? "green" : "default"}>
                {detail.is_active ? "Đang hoạt động" : "Đã vô hiệu hóa"}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Ngày tạo">{new Date(detail.created_at).toLocaleString("vi-VN")}</Descriptions.Item>
            <Descriptions.Item label="Vai trò (Role)">
              <Tag color={detail.role === "staff" ? "blue" : detail.role === "contractor" ? "orange" : "default"}>
                {detail.role.toUpperCase()}
              </Tag>
            </Descriptions.Item>
          </Descriptions>

          <Form form={form} layout="vertical" disabled={!detail.is_active}>
            <Form.Item name="full_name" label="Họ tên" rules={[{ required: true, max: 100 }]}>
              <Input />
            </Form.Item>
            <Form.Item name="email" label="Email" rules={[{ type: "email" }]}>
              <Input />
            </Form.Item>
            {role === "super_admin" && (
              <Form.Item name="role" label="Vai trò" rules={[{ required: true }]}>
                <Select
                  options={[
                    { value: "resident", label: "Cư dân/Nhân viên thường" },
                    { value: "staff", label: "Staff (Ban quản lý)" },
                    { value: "contractor", label: "Contractor (Nhà thầu/Khách VIP)" },
                  ]}
                />
              </Form.Item>
            )}
            <Button type="primary" onClick={handleSave} loading={saving} disabled={!detail.is_active}>
              Lưu thay đổi
            </Button>
          </Form>

          <Typography.Title level={5} style={{ marginTop: 24 }}>
            Ảnh enrollment ({detail.embeddings.length})
          </Typography.Title>
          <List
            size="small"
            dataSource={detail.embeddings}
            renderItem={(e) => (
              <List.Item
                actions={[
                  <Popconfirm
                    key="delete"
                    title="Xóa embedding này?"
                    onConfirm={() => handleDeleteEmbedding(e.embedding_id)}
                    disabled={!detail.is_active}
                  >
                    <Button icon={<DeleteOutlined />} danger size="small" disabled={!detail.is_active} />
                  </Popconfirm>,
                ]}
              >
                <Typography.Text ellipsis style={{ maxWidth: 300 }}>
                  {e.source_image_path}
                </Typography.Text>
              </List.Item>
            )}
          />

          {detail.is_active && (
            <div style={{ marginTop: 12 }}>
              <Upload
                fileList={newImages}
                beforeUpload={() => false}
                onChange={({ fileList: fl }) => setNewImages(fl.slice(0, 8))}
                accept=".jpg,.jpeg,.png"
                multiple
                showUploadList={{ showRemoveIcon: true }}
              >
                <Button icon={<UploadOutlined />}>Chọn thêm ảnh</Button>
              </Upload>
              <Button
                type="dashed"
                style={{ marginTop: 8 }}
                onClick={handleAddEmbeddings}
                loading={uploading}
                disabled={newImages.length === 0}
              >
                Tải lên {newImages.length} ảnh
              </Button>
            </div>
          )}

          <Space style={{ marginTop: 24 }}>
            {detail.is_active ? (
              <Popconfirm title="Vô hiệu hóa người dùng này?" onConfirm={handleSoftDelete}>
                <Button danger>Vô hiệu hóa</Button>
              </Popconfirm>
            ) : (
              <Popconfirm
                title="Khôi phục người dùng này?"
                onConfirm={handleRestore}
                disabled={role !== "super_admin"}
              >
                <Button type="primary" disabled={role !== "super_admin"}>
                  Khôi phục
                </Button>
              </Popconfirm>
            )}
            {!detail.is_active && role !== "super_admin" && (
              <Typography.Text type="secondary">Chỉ Super Admin được khôi phục</Typography.Text>
            )}
          </Space>
        </>
      )}
    </Drawer>
  );
}
