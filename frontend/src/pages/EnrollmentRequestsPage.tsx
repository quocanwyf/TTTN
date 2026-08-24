import { Button, Card, Form, Space, Table, Tag, Typography, message, Modal, Input, Select, InputNumber } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useState } from "react";
import { createInvitation, listEnrollmentRequests, listInvitations, revokeInvitation, reviewEnrollmentRequest, type EnrollmentRequestItem, type InvitationItem } from "../api/enrollmentRequests";
import { QRCodeSVG } from "qrcode.react";
import ProtectedImage from "../components/ProtectedImage";
import { extractErrorMessage } from "../api/errors";

const PAGE_SIZE = 10;

export default function EnrollmentRequestsPage() {
  const [data, setData] = useState<EnrollmentRequestItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [reviewing, setReviewing] = useState<EnrollmentRequestItem | null>(null);
  const [notes, setNotes] = useState("");
  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteLink, setInviteLink] = useState("");
  const [invitations, setInvitations] = useState<InvitationItem[]>([]);
  const [inviteForm] = Form.useForm();

  async function handleCreateInvitation() {
    try {
      const values = await inviteForm.validateFields();
      const result = await createInvitation(values);
      const link = `${window.location.origin}/self-service?token=${encodeURIComponent(result.token)}`;
      setInviteLink(link);
      message.success("Đã tạo lời mời một lần");
      setInvitations(await listInvitations());
    } catch (err) {
      if (err && typeof err === "object" && "errorFields" in err) return;
      message.error(extractErrorMessage(err, "Không tạo được lời mời"));
    }
  }
  async function openInvitations() { setInviteOpen(true); setInviteLink(""); try { setInvitations(await listInvitations()); } catch (err) { message.error(extractErrorMessage(err, "Không tải được lời mời")); } }
  async function revoke(id: number) { try { await revokeInvitation(id); setInvitations(await listInvitations()); message.success("Đã thu hồi lời mời"); } catch (err) { message.error(extractErrorMessage(err, "Không thu hồi được lời mời")); } }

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
    <Card title="Yêu cầu đăng ký từ PWA" extra={<Button type="primary" onClick={openInvitations}>Quản lý lời mời + QR</Button>}>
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
          <Space orientation="vertical" style={{ width: "100%" }}>
            <Typography.Text strong>Họ tên:</Typography.Text> {reviewing.full_name}
            <Typography.Text strong>Mã định danh:</Typography.Text> {reviewing.user_code}
            <Typography.Text strong>Số điện thoại:</Typography.Text> {reviewing.phone || "—"}
            
            <Typography.Text strong style={{ marginTop: 16 }}>Ảnh khuôn mặt đã nộp:</Typography.Text>
            <Space wrap>
              {reviewing.images.map((img) => (
                <ProtectedImage
                  key={img.image_id}
                  path={`/media/${img.image_path}`}
                  width={100}
                  height={100}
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
      <Modal title="Quản lý lời mời đăng ký" open={inviteOpen} onCancel={() => setInviteOpen(false)} width={820}
        footer={inviteLink ? <Button onClick={() => navigator.clipboard.writeText(inviteLink)}>Sao chép liên kết</Button> : <Button type="primary" onClick={handleCreateInvitation}>Tạo lời mời</Button>}>
        {inviteLink ? <Space orientation="vertical" align="center" style={{ width: "100%" }}><QRCodeSVG value={inviteLink} size={220} /><Input.TextArea value={inviteLink} readOnly autoSize /></Space> :
        <Form form={inviteForm} layout="vertical" initialValues={{ role: "resident", expires_in_hours: 24 }}>
          <Form.Item name="full_name" label="Họ và tên" rules={[{ required: true, max: 100 }]}><Input /></Form.Item>
          <Form.Item name="user_code" label="Mã định danh" rules={[{ required: true, max: 30 }]}><Input /></Form.Item>
          <Form.Item name="role" label="Nhóm" rules={[{ required: true }]}><Select options={[{value:"resident",label:"Cư dân"},{value:"staff",label:"Nhân viên"},{value:"contractor",label:"Nhà thầu/Dịch vụ"}]} /></Form.Item>
          <Form.Item name="phone" label="Số điện thoại"><Input /></Form.Item>
          <Form.Item name="email" label="Email" rules={[{ type: "email" }]}><Input /></Form.Item>
          <Form.Item name="expires_in_hours" label="Hiệu lực (giờ)" rules={[{ required: true }]}><InputNumber min={1} max={168} style={{width:"100%"}} /></Form.Item>
        </Form>}
        {!inviteLink && <Table<InvitationItem> size="small" rowKey="invitation_id" dataSource={invitations} pagination={{pageSize:5}} columns={[
          {title:"Mã",dataIndex:"user_code"},{title:"Họ tên",dataIndex:"full_name"},
          {title:"Trạng thái",dataIndex:"status",render:(v)=><Tag color={v === "ACTIVE" ? "green" : "default"}>{v}</Tag>},
          {title:"",render:(_,r)=>r.status === "ACTIVE" ? <Button danger type="link" onClick={()=>revoke(r.invitation_id)}>Thu hồi</Button> : null},
        ]} style={{marginTop:20}} />}
      </Modal>
    </Card>
  );
}
