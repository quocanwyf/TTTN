import {
  DeleteOutlined,
  EditOutlined,
  PlusOutlined,
  WifiOutlined,
} from "@ant-design/icons";
import {
  Button,
  Card,
  Form,
  Input,
  Modal,
  Popconfirm,
  Space,
  Table,
  Tag,
  Tooltip,
  Typography,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import { useEffect, useState } from "react";
import {
  type CameraCreateBody,
  type CameraDetail,
  type CameraUpdateBody,
  createCamera,
  deleteCamera,
  listCameras,
  updateCamera,
} from "../api/cameras";
import { extractErrorMessage } from "../api/errors";
import { useAuthStore } from "../store/authStore";
import type { CameraItem } from "../api/types";

// ── Design tokens ────────────────────────────────────────────────────────────
const STATUS_STYLE: Record<CameraItem["status"], React.CSSProperties> = {
  ONLINE:  { background: "#edf2ec", color: "#2D3A31", border: "1px solid #8C9A84" },
  OFFLINE: { background: "#F2F0EB", color: "#6B7A6E", border: "1px solid #E6E2DA" },
  ERROR:   { background: "#fdf0ef", color: "#a33228", border: "1px solid #e05c5c" },
};

const STATUS_LABEL: Record<CameraItem["status"], string> = {
  ONLINE:  "Đang hoạt động",
  OFFLINE: "Ngoại tuyến",
  ERROR:   "Mất kết nối (lỗi)",
};

// ── Camera Modal (Create / Edit) ─────────────────────────────────────────────
interface CameraModalProps {
  open: boolean;
  initial?: CameraDetail | null;
  onClose: () => void;
  onSuccess: () => void;
}

function CameraModal({ open, initial, onClose, onSuccess }: CameraModalProps) {
  const [form] = Form.useForm<CameraCreateBody>();
  const [loading, setLoading] = useState(false);
  const isEdit = !!initial;

  useEffect(() => {
    if (open) {
      form.setFieldsValue(
        initial
          ? {
              camera_name: initial.camera_name,
              location: initial.location ?? "",
              connection_string: initial.connection_string,
            }
          : { camera_name: "", location: "", connection_string: "" },
      );
    }
  }, [open, initial, form]);

  async function handleSubmit() {
    let values: CameraCreateBody | CameraUpdateBody;
    try {
      values = await form.validateFields();
    } catch {
      return;
    }
    setLoading(true);
    try {
      if (isEdit && initial) {
        await updateCamera(initial.camera_id, values as CameraUpdateBody);
        message.success("Đã cập nhật camera");
      } else {
        await createCamera(values as CameraCreateBody);
        message.success("Đã thêm camera mới");
      }
      onSuccess();
    } catch (err) {
      message.error(extractErrorMessage(err, "Thao tác thất bại"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <Modal
      open={open}
      title={
        <span style={{ fontFamily: "var(--font-heading)", fontSize: 20, fontWeight: 700 }}>
          {isEdit ? "Sửa thông tin camera" : "Thêm camera mới"}
        </span>
      }
      onCancel={onClose}
      footer={
        <Space>
          <Button
            onClick={onClose}
            style={{ borderRadius: 9999, borderColor: "#8C9A84", color: "#8C9A84", height: 40 }}
          >
            Hủy
          </Button>
          <Button
            type="primary"
            loading={loading}
            onClick={handleSubmit}
            style={{ borderRadius: 9999, height: 40, paddingInline: 24 }}
          >
            {isEdit ? "Lưu thay đổi" : "Thêm camera"}
          </Button>
        </Space>
      }
      styles={{ body: { paddingTop: 16 } }}
    >
      <Form form={form} layout="vertical" requiredMark={false}>
        <Form.Item
          name="camera_name"
          label={<span style={{ fontWeight: 500 }}>Tên camera</span>}
          rules={[{ required: true, message: "Vui lòng nhập tên camera" }]}
        >
          <Input placeholder="VD: Cổng chính, Cửa kho B..." style={{ height: 40 }} />
        </Form.Item>

        <Form.Item
          name="location"
          label={<span style={{ fontWeight: 500 }}>Vị trí lắp đặt</span>}
        >
          <Input placeholder="VD: Tầng 1, Hành lang A..." style={{ height: 40 }} />
        </Form.Item>

        <Form.Item
          name="connection_string"
          label={<span style={{ fontWeight: 500 }}>Connection String</span>}
          rules={[{ required: true, message: "Vui lòng nhập connection string" }]}
          extra={
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Webcam cục bộ: <code>0</code> · IP Camera: <code>rtsp://ip:port/stream</code> · ESP32-CAM: địa chỉ IP
            </Typography.Text>
          }
        >
          <Input placeholder="0 hoặc rtsp://192.168.1.x:554/..." style={{ height: 40 }} />
        </Form.Item>
      </Form>
    </Modal>
  );
}

// ── Main Page ────────────────────────────────────────────────────────────────
export default function CamerasPage() {
  const admin = useAuthStore((s) => s.admin);
  const isSuperAdmin = admin?.role === "super_admin";

  const [data, setData] = useState<CameraDetail[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<CameraDetail | null>(null);

  async function fetchData() {
    setLoading(true);
    try {
      // listCameras trả CameraItem[], nhưng backend PUT trả thêm connection_string
      // cast tạm — backend GET đã trả connection_string qua _to_out()
      const list = await listCameras() as unknown as CameraDetail[];
      setData(list);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được danh sách camera"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchData();
    const timer = setInterval(fetchData, 15000);
    return () => clearInterval(timer);
  }, []);

  async function handleDelete(cam: CameraDetail) {
    try {
      await deleteCamera(cam.camera_id);
      message.success(`Đã xóa camera "${cam.camera_name}"`);
      fetchData();
    } catch (err) {
      message.error(extractErrorMessage(err, "Không thể xóa camera"));
    }
  }

  function openCreate() {
    setEditing(null);
    setModalOpen(true);
  }

  function openEdit(cam: CameraDetail) {
    setEditing(cam);
    setModalOpen(true);
  }

  const columns: ColumnsType<CameraDetail> = [
    {
      title: "Tên camera",
      dataIndex: "camera_name",
      key: "camera_name",
      render: (name: string) => (
        <span style={{ fontWeight: 600, color: "#2D3A31" }}>{name}</span>
      ),
    },
    {
      title: "Vị trí",
      dataIndex: "location",
      key: "location",
      render: (v: string | null) =>
        v ? <span>{v}</span> : <Typography.Text type="secondary">—</Typography.Text>,
    },
    {
      title: "Connection String",
      dataIndex: "connection_string",
      key: "connection_string",
      render: (v: string) => (
        <code
          style={{
            background: "#F2F0EB",
            borderRadius: 6,
            padding: "2px 8px",
            fontSize: 13,
            color: "#6B7A6E",
          }}
        >
          {v}
        </code>
      ),
    },
    {
      title: "Trạng thái",
      dataIndex: "status",
      key: "status",
      render: (s: CameraItem["status"]) => (
        <Tag
          icon={s === "ONLINE" ? <WifiOutlined /> : undefined}
          style={{ borderRadius: 9999, ...STATUS_STYLE[s] }}
        >
          {STATUS_LABEL[s]}
        </Tag>
      ),
    },
    {
      title: "Heartbeat gần nhất",
      dataIndex: "last_heartbeat",
      key: "last_heartbeat",
      render: (v: string | null) =>
        v ? (
          <Typography.Text style={{ fontSize: 13 }}>
            {dayjs(v).format("DD/MM/YYYY HH:mm:ss")}
          </Typography.Text>
        ) : (
          <Typography.Text type="secondary">Chưa từng kết nối</Typography.Text>
        ),
    },
    ...(isSuperAdmin
      ? [
          {
            title: "",
            key: "actions",
            width: 100,
            render: (_: unknown, record: CameraDetail) => (
              <Space>
                <Tooltip title="Sửa">
                  <Button
                    type="text"
                    icon={<EditOutlined />}
                    style={{ color: "#8C9A84" }}
                    onClick={() => openEdit(record)}
                  />
                </Tooltip>
                <Popconfirm
                  title={
                    record.status === "ONLINE"
                      ? "Camera đang ONLINE — không thể xóa!"
                      : `Xóa camera "${record.camera_name}"?`
                  }
                  description={
                    record.status !== "ONLINE"
                      ? "Thao tác này không thể hoàn tác."
                      : undefined
                  }
                  okText="Xóa"
                  cancelText="Hủy"
                  okButtonProps={{
                    danger: true,
                    disabled: record.status === "ONLINE",
                    style: { borderRadius: 9999 },
                  }}
                  cancelButtonProps={{ style: { borderRadius: 9999 } }}
                  onConfirm={() => handleDelete(record)}
                >
                  <Tooltip title={record.status === "ONLINE" ? "Không thể xóa camera đang ONLINE" : "Xóa"}>
                    <Button
                      type="text"
                      icon={<DeleteOutlined />}
                      style={{ color: record.status === "ONLINE" ? "#DCCFC2" : "#C27B66" }}
                      disabled={record.status === "ONLINE"}
                    />
                  </Tooltip>
                </Popconfirm>
              </Space>
            ),
          },
        ]
      : []),
  ];

  return (
    <>
      <Card
        title={
          <Space style={{ justifyContent: "space-between", width: "100%" }}>
            <h2
              style={{
                fontFamily: "var(--font-heading)",
                fontSize: 24,
                fontWeight: 700,
                margin: 0,
              }}
            >
              Quản lý{" "}
              <em style={{ fontStyle: "italic", color: "var(--color-sage)" }}>
                thiết bị
              </em>
            </h2>
            {isSuperAdmin && (
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={openCreate}
                style={{
                  borderRadius: 9999,
                  fontWeight: 500,
                  height: 40,
                  paddingInline: 20,
                }}
              >
                Thêm camera
              </Button>
            )}
          </Space>
        }
      >
        <Typography.Paragraph type="secondary" style={{ marginBottom: 16 }}>
          Trạng thái tự cập nhật qua WebSocket{" "}
          <code>/ws/recognition/&#123;camera_id&#125;</code> — làm mới mỗi 15s.
          {!isSuperAdmin && " (Chỉ super_admin được thêm/sửa/xóa thiết bị.)"}
        </Typography.Paragraph>

        <Table<CameraDetail>
          rowKey="camera_id"
          columns={columns}
          dataSource={data}
          loading={loading}
          pagination={false}
          style={{ borderRadius: 16, overflow: "hidden", border: "1px solid #E6E2DA" }}
        />
      </Card>

      <CameraModal
        open={modalOpen}
        initial={editing}
        onClose={() => setModalOpen(false)}
        onSuccess={() => {
          setModalOpen(false);
          fetchData();
        }}
      />
    </>
  );
}
