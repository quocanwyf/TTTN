import { DeleteOutlined } from "@ant-design/icons";
import { Button, Card, DatePicker, Empty, Pagination, Popconfirm, Select, Space, Tag, Typography, message } from "antd";
import dayjs, { Dayjs } from "dayjs";
import { useEffect, useState } from "react";
import { deleteUnknownLog, listUnknownLogs, markUnknownLogReviewed } from "../api/unknownLogs";
import ProtectedImage from "../components/ProtectedImage";
import { extractErrorMessage } from "../api/errors";
import type { UnknownLogItem } from "../api/types";
import { useAuthStore } from "../store/authStore";

const { RangePicker } = DatePicker;
const PAGE_SIZE = 12;
const DATE_FMT = "YYYY-MM-DD";

export default function UnknownLogsPage() {
  const isSuperAdmin = useAuthStore((s) => s.admin?.role === "super_admin");

  const [range, setRange] = useState<[Dayjs, Dayjs] | null>(null);
  const [isReviewed, setIsReviewed] = useState<boolean | undefined>(undefined);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<UnknownLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  async function fetchData() {
    setLoading(true);
    try {
      const res = await listUnknownLogs({
        from: range ? range[0].format(DATE_FMT) : undefined,
        to: range ? range[1].format(DATE_FMT) : undefined,
        is_reviewed: isReviewed,
        page,
        limit: PAGE_SIZE,
      });
      setData(res.data);
      setTotal(res.meta.total);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được Unknown Log"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [range, isReviewed, page]);

  async function toggleReviewed(log: UnknownLogItem) {
    try {
      await markUnknownLogReviewed(log.unknown_log_id, !log.is_reviewed);
      setData((cur) => cur.map((l) => (l.unknown_log_id === log.unknown_log_id ? { ...l, is_reviewed: !l.is_reviewed } : l)));
    } catch (err) {
      message.error(extractErrorMessage(err, "Không cập nhật được trạng thái"));
    }
  }

  async function remove(log: UnknownLogItem) {
    try {
      await deleteUnknownLog(log.unknown_log_id);
      message.success("Đã xóa");
      fetchData();
    } catch (err) {
      message.error(extractErrorMessage(err, "Không xóa được"));
    }
  }

  return (
    <Card>
      <Space style={{ marginBottom: 16 }} wrap>
        <RangePicker
          allowClear
          onChange={(v) => {
            setPage(1);
            setRange(v && v[0] && v[1] ? [v[0], v[1]] : null);
          }}
        />
        <Select<"true" | "false">
          allowClear
          placeholder="Trạng thái duyệt"
          style={{ width: 180 }}
          onChange={(v) => {
            setPage(1);
            setIsReviewed(v === undefined ? undefined : v === "true");
          }}
          options={[
            { value: "true", label: "Đã duyệt" },
            { value: "false", label: "Chưa duyệt" },
          ]}
        />
      </Space>

      <Typography.Text type="secondary">Tổng {total} bản ghi</Typography.Text>

      {!loading && data.length === 0 ? (
        <Empty style={{ margin: "32px 0" }} description="Không có Unknown Log nào" />
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 16, marginTop: 12 }}>
          {data.map((log) => (
            <Card
              key={log.unknown_log_id}
              size="small"
              cover={<ProtectedImage path={log.image_url.replace("/api/v1", "")} height={160} />}
              actions={[
                <Button key="review" type="link" onClick={() => toggleReviewed(log)}>
                  {log.is_reviewed ? "Bỏ duyệt" : "Đánh dấu đã duyệt"}
                </Button>,
                ...(isSuperAdmin
                  ? [
                      <Popconfirm
                        key="delete"
                        title="Xóa Unknown Log này?"
                        description="Xóa cả ảnh lưu trữ, không thể hoàn tác."
                        okText="Xóa"
                        cancelText="Hủy"
                        onConfirm={() => remove(log)}
                      >
                        <Button type="link" danger icon={<DeleteOutlined />} />
                      </Popconfirm>,
                    ]
                  : []),
              ]}
            >
              <Typography.Text style={{ display: "block" }}>{dayjs(log.captured_at).format("DD/MM/YYYY HH:mm:ss")}</Typography.Text>
              <Space size={4} style={{ marginTop: 4 }}>
                <Tag color={log.is_reviewed ? "green" : "gold"}>{log.is_reviewed ? "Đã duyệt" : "Chưa duyệt"}</Tag>
                {log.max_similarity_score !== null && <Tag>sim {log.max_similarity_score.toFixed(2)}</Tag>}
              </Space>
            </Card>
          ))}
        </div>
      )}

      <Pagination
        style={{ marginTop: 16, textAlign: "right" }}
        current={page}
        pageSize={PAGE_SIZE}
        total={total}
        onChange={setPage}
        showSizeChanger={false}
      />
    </Card>
  );
}
