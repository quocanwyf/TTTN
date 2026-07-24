import { Card, Table, Tag, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import { useEffect, useState } from "react";
import { listCameras } from "../api/cameras";
import { extractErrorMessage } from "../api/errors";
import type { CameraItem } from "../api/types";

const STATUS_COLOR: Record<CameraItem["status"], string> = {
  ONLINE: "green",
  OFFLINE: "default",
  ERROR: "red",
};

const STATUS_LABEL: Record<CameraItem["status"], string> = {
  ONLINE: "Đang hoạt động",
  OFFLINE: "Ngoại tuyến",
  ERROR: "Mất kết nối (lỗi)",
};

export default function CamerasPage() {
  const [data, setData] = useState<CameraItem[]>([]);
  const [loading, setLoading] = useState(false);

  async function fetchData() {
    setLoading(true);
    try {
      setData(await listCameras());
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

  const columns: ColumnsType<CameraItem> = [
    { title: "Tên camera", dataIndex: "camera_name", key: "camera_name" },
    { title: "Vị trí", dataIndex: "location", key: "location", render: (v: string | null) => v ?? "—" },
    {
      title: "Trạng thái",
      dataIndex: "status",
      key: "status",
      render: (s: CameraItem["status"]) => <Tag color={STATUS_COLOR[s]}>{STATUS_LABEL[s]}</Tag>,
    },
    {
      title: "Heartbeat gần nhất",
      dataIndex: "last_heartbeat",
      key: "last_heartbeat",
      render: (v: string | null) => (v ? dayjs(v).format("DD/MM/YYYY HH:mm:ss") : "Chưa từng kết nối"),
    },
  ];

  return (
    <Card>
      <Typography.Paragraph type="secondary">
        Trạng thái do backend tự cập nhật khi có kết nối WebSocket <code>/ws/recognition/{"{camera_id}"}</code> — tự làm mới mỗi 15s.
      </Typography.Paragraph>
      <Table<CameraItem> rowKey="camera_id" columns={columns} dataSource={data} loading={loading} pagination={false} />
    </Card>
  );
}
