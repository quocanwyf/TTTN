import { Button, Card, Image, Space, Table, Tag, Typography, message, Modal, Input } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useState } from "react";
import { listEnrollmentRequests, reviewEnrollmentRequest, type EnrollmentRequestItem } from "../api/enrollmentRequests";
import { extractErrorMessage } from "../api/errors";

const PAGE_SIZE = 10;

export default function EnrollmentRequestsPage() {
  const [data, setData] = useState<EnrollmentRequestItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [reviewing, setReviewing] = useState<EnrollmentRequestItem | null>(null);
  const [notes, setNotes] = useState("");

  async function fetchRequests() {
    setLoading(true);
    try {
      const res = await listEnrollmentRequests({ page, limit: PAGE_SIZE });
      setData(res.data);
      setTotal(res.meta.total);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được danh sách yêu cầu"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchRequests();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  async function handleReview(action: "APPROVE" | "REJECT") {
    if (!reviewing) return;
    try {
      const res = await reviewEnrollmentRequest(reviewing.request_id, { action, notes });
      if (action === "APPROVE") {
        message.success(`Đã tạo người dùng mới! ${res.embeddings_created} ảnh được thêm.`);
        if (res.rejected_images && res.rejected_images.length > 0) {
          const rejects = res.rejected_images.map(r => `${r.filename}: ${r.reason}`).join("; ");
          message.warning(`Một số ảnh bị lỗi: ${rejects}`, 8);
        }
      } else {
        message.info("Đã từ chối yêu cầu.");
      }
      setReviewing(null);
      setNotes("");
      fetchRequests();
    } catch (err) {
      message.error(extractErrorMessage(err, "Lỗi khi xử lý yêu cầu"));
    }
  }

  const columns: ColumnsType<EnrollmentRequestItem> = [
    { title: "Thời gian", dataIndex: "created_at", key: "created_at", render: (v) => new Date(v).toLocaleString("vi-VN") },
    { title: "Họ tên", dataIndex: "full_name", key: "full_name" },
    { title: "Mã định danh", dataIndex: "user_code", key: "user_code" },
    { title: "Nhóm", dataIndex: "role", key: "role" },
    { 
      title: "Trạng thái", 
      dataIndex: "status", 
      key: "status",
      render: (v) => {
        if (v === "PENDING") return <Tag color="orange">Chờ duyệt</Tag>;
        if (v === "APPROVED") return <Tag color="green">Đã duyệt</Tag>;
        return <Tag color="red">Từ chối</Tag>;
      }
    },
    {
      title: "",
      key: "actions",
      render: (_, record) => record.status === "PENDING" && (
        <Button type="primary" onClick={() => { setReviewing(record); setNotes(""); }}>Duyệt</Button>
      ),
    },
  ];

  return (
    <Card title="Yêu cầu đăng ký từ PWA">
      <Table<EnrollmentRequestItem>
        rowKey="request_id"
        columns={columns}
        dataSource={data}
        loading={loading}
        pagination={{
          current: page,
          pageSize: PAGE_SIZE,
          total,
          onChange: setPage,
        }}
      />

      <Modal
        title="Duyệt yêu cầu đăng ký"
        open={!!reviewing}
        onCancel={() => setReviewing(null)}
        footer={[
          <Button key="reject" danger onClick={() => handleReview("REJECT")}>
            Từ chối
          </Button>,
          <Button key="approve" type="primary" onClick={() => handleReview("APPROVE")}>
            Phê duyệt & Tạo User
          </Button>,
        ]}
        width={600}
      >
        {reviewing && (
          <Space direction="vertical" style={{ width: "100%" }}>
            <Typography.Text strong>Họ tên:</Typography.Text> {reviewing.full_name}
            <Typography.Text strong>Mã định danh:</Typography.Text> {reviewing.user_code}
            <Typography.Text strong>Số điện thoại:</Typography.Text> {reviewing.phone || "—"}
            
            <Typography.Text strong style={{ marginTop: 16 }}>Ảnh khuôn mặt đã nộp:</Typography.Text>
            <Space wrap>
              {reviewing.images.map((img) => (
                <Image
                  key={img.image_id}
                  src={`http://localhost:8000/media/${img.image_path}`}
                  width={100}
                  height={100}
                  style={{ objectFit: "cover", borderRadius: 8 }}
                />
              ))}
            </Space>

            <Typography.Text strong style={{ marginTop: 16 }}>Ghi chú (tuỳ chọn):</Typography.Text>
            <Input.TextArea 
              value={notes} 
              onChange={e => setNotes(e.target.value)}
              placeholder="Ghi chú lý do từ chối (nếu có)..." 
              rows={3} 
            />
          </Space>
        )}
      </Modal>
    </Card>
  );
}
