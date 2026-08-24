import { PlusOutlined, SearchOutlined } from "@ant-design/icons";
import { Button, Card, Input, Select, Space, Table, Tag, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useState } from "react";
import { deleteVisitor, listVisitors, type VisitorItem } from "../../api/visitors";
import { extractErrorMessage } from "../../api/errors";
import VisitorEnrollModal from "./VisitorEnrollModal";

const PAGE_SIZE = 10;

export default function VisitorManagementPage() {
  const [search, setSearch] = useState("");
  const [isActiveFilter, setIsActiveFilter] = useState<boolean | undefined>(undefined);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<VisitorItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [enrollOpen, setEnrollOpen] = useState(false);

  async function fetchVisitors() {
    setLoading(true);
    try {
      const res = await listVisitors({
        search: search || undefined,
        is_active: isActiveFilter,
        page,
        limit: PAGE_SIZE,
      });
      setData(res.data);
      setTotal(res.meta.total);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được danh sách khách"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchVisitors();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, isActiveFilter, page]);

  async function handleDelete(id: number) {
    try {
      await deleteVisitor(id);
      message.success("Đã vô hiệu hóa khách thành công");
      fetchVisitors();
    } catch (err) {
      message.error(extractErrorMessage(err, "Lỗi khi xóa/vô hiệu hóa khách"));
    }
  }

  const columns: ColumnsType<VisitorItem> = [
    { title: "Họ tên", dataIndex: "full_name", key: "full_name" },
    { title: "SĐT", dataIndex: "phone", key: "phone", render: (v) => v || "—" },
    { title: "Người bảo lãnh", dataIndex: "host_name", key: "host_name", render: (v) => v || "—" },
    {
      title: "Hiệu lực từ",
      dataIndex: "valid_from",
      key: "valid_from",
      render: (v) => new Date(v).toLocaleString("vi-VN"),
    },
    {
      title: "Hiệu lực đến",
      dataIndex: "valid_until",
      key: "valid_until",
      render: (v) => new Date(v).toLocaleString("vi-VN"),
    },
    {
      title: "Trạng thái",
      key: "status",
      render: (_, record) => {
        const now = new Date();
        const start = new Date(record.valid_from);
        const end = new Date(record.valid_until);
        const isActive = record.is_active && now >= start && now <= end;
        return (
          <Tag color={isActive ? "green" : "default"}>
            {isActive ? "Đang hiệu lực" : !record.is_active ? "Đã kết thúc" : now < start ? "Chưa hiệu lực" : "Hết hạn"}
          </Tag>
        );
      },
    },
    {
      title: "Ảnh",
      dataIndex: "embeddings_count",
      key: "embeddings_count",
      render: (count) => <Tag color={count > 0 ? "blue" : "red"}>{count} ảnh</Tag>,
    },
    {
      title: "",
      key: "actions",
      render: (_, record) => (
        <Button type="link" danger onClick={() => handleDelete(record.visitor_id)}>
          Kết thúc ngay
        </Button>
      ),
    },
  ];

  return (
    <Card>
      <Space style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }} wrap>
        <Space>
          <Input
            placeholder="Tìm theo tên, SĐT"
            prefix={<SearchOutlined />}
            allowClear
            style={{ width: 260 }}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
          />
          <Select<"true" | "false">
            allowClear
            placeholder="Trạng thái hiệu lực"
            style={{ width: 180 }}
            onChange={(v) => {
              setPage(1);
              setIsActiveFilter(v === undefined ? undefined : v === "true");
            }}
            options={[
              { value: "true", label: "Đang hiệu lực" },
              { value: "false", label: "Hết hạn" },
            ]}
          />
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setEnrollOpen(true)}>
          Thêm Khách
        </Button>
      </Space>

      <Typography.Text type="secondary">Tổng {total} khách</Typography.Text>

      <Table<VisitorItem>
        rowKey="visitor_id"
        columns={columns}
        dataSource={data}
        loading={loading}
        style={{ marginTop: 8 }}
        pagination={{
          current: page,
          pageSize: PAGE_SIZE,
          total,
          onChange: setPage,
          showSizeChanger: false,
        }}
      />

      <VisitorEnrollModal
        open={enrollOpen}
        onClose={() => setEnrollOpen(false)}
        onSuccess={() => {
          setEnrollOpen(false);
          fetchVisitors();
        }}
      />
    </Card>
  );
}
