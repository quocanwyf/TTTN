import { DownloadOutlined, PlusOutlined } from "@ant-design/icons";
import { Button, Card, DatePicker, Form, Input, Modal, Select, Space, Table, Tag, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs, { Dayjs } from "dayjs";
import { useEffect, useState } from "react";
import {
  createManualAccessLog,
  exportAccessLogsExcel,
  getAccessLogStatistics,
  getCurrentStatus,
  listAccessLogs,
} from "../api/accessLogs";
import { extractErrorMessage } from "../api/errors";
import type { AccessDirection, AccessLogItem, AccessLogStatDay, CurrentStatus } from "../api/types";
import { listUsers } from "../api/users";
import { listVisitors } from "../api/visitors";
import { useAuthStore } from "../store/authStore";
import AccessBarChart from "../components/charts/AccessBarChart";

const { RangePicker } = DatePicker;
const PAGE_SIZE = 10;
const DATE_FMT = "YYYY-MM-DD";

interface UserOption {
  value: string;
  label: string;
}

export default function AccessLogsPage() {
  const isSuperAdmin = useAuthStore((s) => s.admin?.role === "super_admin");

  const [range, setRange] = useState<[Dayjs, Dayjs]>([dayjs().subtract(6, "day"), dayjs()]);
  const [subject, setSubject] = useState<string | undefined>(undefined);
  const [subjectType, subjectIdText] = subject?.split(":") ?? [];
  const userId = subjectType === "user" ? Number(subjectIdText) : undefined;
  const visitorId = subjectType === "visitor" ? Number(subjectIdText) : undefined;
  const [direction, setDirection] = useState<AccessDirection | undefined>(undefined);
  const [page, setPage] = useState(1);

  const [userOptions, setUserOptions] = useState<UserOption[]>([]);
  const [data, setData] = useState<AccessLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  const [statusUserId, setStatusUserId] = useState<number | undefined>(undefined);
  const [status, setStatus] = useState<CurrentStatus | null>(null);
  const [statusLoading, setStatusLoading] = useState(false);

  const [stats, setStats] = useState<AccessLogStatDay[]>([]);
  const [statsLoading, setStatsLoading] = useState(false);

  const [manualOpen, setManualOpen] = useState(false);
  const [manualForm] = Form.useForm();
  const [manualSubmitting, setManualSubmitting] = useState(false);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    Promise.all([listUsers({ limit: 100 }), listVisitors({ limit: 100 })])
      .then(([users, visitors]) => setUserOptions([
        ...users.data.map((u) => ({ value: `user:${u.user_id}`, label: `${u.full_name} (${u.user_code}) · Người dùng` })),
        ...visitors.data.map((v) => ({ value: `visitor:${v.visitor_id}`, label: `${v.full_name} · Khách` })),
      ]))
      .catch((err) => message.error(extractErrorMessage(err, "Không tải được danh sách người dùng")));
  }, []);

  async function fetchLogs() {
    setLoading(true);
    try {
      const res = await listAccessLogs({
        user_id: userId,
        visitor_id: visitorId,
        from: range[0].format(DATE_FMT),
        to: range[1].format(DATE_FMT),
        direction,
        page,
        limit: PAGE_SIZE,
      });
      setData(res.data);
      setTotal(res.meta.total);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được lịch sử ra/vào"));
    } finally {
      setLoading(false);
    }
  }

  async function fetchStats() {
    setStatsLoading(true);
    try {
      const res = await getAccessLogStatistics({
        from: range[0].format(DATE_FMT),
        to: range[1].format(DATE_FMT),
        group_by: "day",
        user_id: userId,
        visitor_id: visitorId,
      });
      setStats(res.data as AccessLogStatDay[]);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được thống kê"));
    } finally {
      setStatsLoading(false);
    }
  }

  useEffect(() => {
    fetchLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [subject, direction, page, range]);

  useEffect(() => {
    fetchStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [subject, range]);

  async function fetchStatus(uid: number) {
    setStatusLoading(true);
    try {
      setStatus(await getCurrentStatus(uid));
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tra được trạng thái"));
      setStatus(null);
    } finally {
      setStatusLoading(false);
    }
  }

  async function submitManual() {
    try {
      const values = await manualForm.validateFields();
      setManualSubmitting(true);
      await createManualAccessLog({
        ...(String(values.subject).startsWith("user:")
          ? { user_id: Number(String(values.subject).split(":")[1]) }
          : { visitor_id: Number(String(values.subject).split(":")[1]) }),
        direction: values.direction,
        note: values.note || undefined,
      });
      message.success("Đã tạo bản ghi thủ công");
      setManualOpen(false);
      manualForm.resetFields();
      setPage(1);
      fetchLogs();
    } catch (err) {
      if (err && typeof err === "object" && "errorFields" in err) return; // lỗi validate form, đã hiện inline
      message.error(extractErrorMessage(err, "Không tạo được bản ghi thủ công"));
    } finally {
      setManualSubmitting(false);
    }
  }

  async function handleExport() {
    setExporting(true);
    try {
      await exportAccessLogsExcel({
        user_id: userId,
        visitor_id: visitorId,
        from: range[0].format(DATE_FMT),
        to: range[1].format(DATE_FMT),
        direction,
      });
      message.success("Đã xuất file Excel thành công");
    } catch (err) {
      message.error(extractErrorMessage(err, "Không xuất được file Excel"));
    } finally {
      setExporting(false);
    }
  }

  const columns: ColumnsType<AccessLogItem> = [
    { title: "Thời điểm", dataIndex: "event_time", key: "event_time", render: (v: string) => dayjs(v).format("DD/MM/YYYY HH:mm:ss") },
    { 
      title: "Họ tên", 
      dataIndex: "full_name", 
      key: "full_name",
      render: (v: string, record: AccessLogItem) => `${v} (${record.subject_type === 'visitor' ? 'Khách' : 'Cư dân'})`
    },
    {
      title: "Chiều",
      dataIndex: "direction",
      key: "direction",
      render: (d: AccessDirection) => <Tag color={d === "IN" ? "green" : "orange"}>{d === "IN" ? "Vào" : "Ra"}</Tag>,
    },
    { title: "Camera", dataIndex: "camera_id", key: "camera_id", render: (v: number | null) => v ?? "Thủ công" },
    { title: "Nguồn", dataIndex: "source", key: "source", render: (v) => <Tag>{v === "AUTO" ? "Tự động" : "Thủ công"}</Tag> },
    { title: "Ghi chú", dataIndex: "note", key: "note", render: (v) => v || "—" },
  ];

  return (
    <Space orientation="vertical" size={16} style={{ width: "100%" }}>
      <Card title="Thống kê theo ngày">
        {statsLoading ? <Typography.Text type="secondary">Đang tải...</Typography.Text> : <AccessBarChart data={stats} />}
      </Card>

      <Card title="Tra cứu trạng thái hiện tại (IN/OUT)">
        <Space wrap>
          <Select<string>
            showSearch
            placeholder="Chọn người dùng"
            style={{ width: 260 }}
            options={userOptions}
            optionFilterProp="label"
            onChange={(v) => {
              if (!v.startsWith("user:")) { message.info("Tra cứu trạng thái hiện tại chỉ áp dụng cho người dùng"); return; }
              const uid = Number(v.split(":")[1]);
              setStatusUserId(uid);
              fetchStatus(uid);
            }}
          />
          {statusLoading && <Typography.Text type="secondary">Đang tra...</Typography.Text>}
          {!statusLoading && status && statusUserId === status.user_id && (
            <>
              <Tag color={status.current_state === "INSIDE" ? "green" : "default"} style={{ fontSize: 14, padding: "4px 12px" }}>
                {status.current_state === "INSIDE" ? "ĐANG Ở TRONG" : "ĐANG Ở NGOÀI"}
              </Tag>
              {status.last_event && (
                <Typography.Text type="secondary">
                  Sự kiện gần nhất: {status.last_event.direction === "IN" ? "Vào" : "Ra"} lúc{" "}
                  {dayjs(status.last_event.event_time).format("DD/MM/YYYY HH:mm:ss")}
                </Typography.Text>
              )}
            </>
          )}
        </Space>
      </Card>

      <Card>
        <Space style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }} wrap>
          <Space wrap>
            <RangePicker
              value={range}
              allowClear={false}
              onChange={(v) => {
                if (v && v[0] && v[1]) {
                  setPage(1);
                  setRange([v[0], v[1]]);
                }
              }}
            />
            <Select<string>
              showSearch
              allowClear
              placeholder="Lọc người dùng hoặc khách"
              style={{ width: 220 }}
              options={userOptions}
              optionFilterProp="label"
              onChange={(v) => {
                setPage(1);
                setSubject(v);
              }}
            />
            <Select<AccessDirection>
              allowClear
              placeholder="Chiều"
              style={{ width: 140 }}
              options={[
                { value: "IN", label: "Vào" },
                { value: "OUT", label: "Ra" },
              ]}
              onChange={(v) => {
                setPage(1);
                setDirection(v);
              }}
            />
          </Space>
          <Space>
            <Button
              icon={<DownloadOutlined />}
              loading={exporting}
              onClick={handleExport}
              style={{
                borderRadius: 9999,
                height: 40,
                borderColor: "#8C9A84",
                color: "#8C9A84",
                fontWeight: 500,
              }}
            >
              Xuất Excel
            </Button>
            {isSuperAdmin && (
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setManualOpen(true)}
                style={{ borderRadius: 9999, height: 40, paddingInline: 20 }}
              >
                Hiệu chỉnh thủ công
              </Button>
            )}
          </Space>
        </Space>

        <Typography.Text type="secondary">Tổng {total} sự kiện</Typography.Text>

        <Table<AccessLogItem>
          rowKey="access_log_id"
          columns={columns}
          dataSource={data}
          loading={loading}
          style={{ marginTop: 8 }}
          pagination={{ current: page, pageSize: PAGE_SIZE, total, onChange: setPage, showSizeChanger: false }}
        />
      </Card>

      <Modal
        title="Hiệu chỉnh AccessLog thủ công (FR-16)"
        open={manualOpen}
        onCancel={() => setManualOpen(false)}
        onOk={submitManual}
        confirmLoading={manualSubmitting}
        okText="Tạo"
        cancelText="Hủy"
      >
        <Typography.Paragraph type="secondary">
          Dùng khi camera bỏ sót sự kiện làm lệch chiều IN/OUT. Không áp dụng 3 guard chống nhiễu — chỉ dùng khi chắc chắn.
        </Typography.Paragraph>
        <Form form={manualForm} layout="vertical">
          <Form.Item name="subject" label="Người dùng hoặc khách" rules={[{ required: true, message: "Chọn đối tượng" }]}>
            <Select showSearch options={userOptions} optionFilterProp="label" placeholder="Chọn đối tượng" />
          </Form.Item>
          <Form.Item name="direction" label="Chiều" rules={[{ required: true, message: "Chọn chiều" }]}>
            <Select
              options={[
                { value: "IN", label: "Vào" },
                { value: "OUT", label: "Ra" },
              ]}
              placeholder="Chọn chiều"
            />
          </Form.Item>
          <Form.Item name="note" label="Ghi chú">
            <Input.TextArea rows={2} placeholder="Lý do hiệu chỉnh (tùy chọn)" />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
