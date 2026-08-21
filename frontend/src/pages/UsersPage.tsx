import { PlusOutlined, SearchOutlined } from "@ant-design/icons";
import { Button, Card, Input, Select, Space, Table, Tag, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useState } from "react";
import { listUsers } from "../api/users";
import { extractErrorMessage } from "../api/errors";
import type { UserListItem } from "../api/types";
import EnrollmentModal from "./users/EnrollmentModal";
import UserDetailDrawer from "./users/UserDetailDrawer";

const PAGE_SIZE = 10;

export default function UsersPage() {
  const [search, setSearch] = useState("");
  const [isActiveFilter, setIsActiveFilter] = useState<boolean | undefined>(undefined);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<UserListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [enrollOpen, setEnrollOpen] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);

  async function fetchUsers() {
    setLoading(true);
    try {
      const res = await listUsers({
        search: search || undefined,
        is_active: isActiveFilter,
        page,
        limit: PAGE_SIZE,
      });
      setData(res.data);
      setTotal(res.meta.total);
    } catch (err) {
      message.error(extractErrorMessage(err, "Không tải được danh sách người dùng"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchUsers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, isActiveFilter, page]);

  const columns: ColumnsType<UserListItem> = [
    { title: "Mã số", dataIndex: "user_code", key: "user_code" },
    { title: "Họ tên", dataIndex: "full_name", key: "full_name" },
    { title: "Email", dataIndex: "email", key: "email", render: (v: string | null) => v ?? "—" },
    {
      title: "Vai trò",
      dataIndex: "role",
      key: "role",
      render: (role: string) => (
        <Tag color={role === "staff" ? "blue" : role === "contractor" ? "orange" : "default"}>
          {role.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: "Trạng thái",
      dataIndex: "is_active",
      key: "is_active",
      render: (active: boolean) => <Tag color={active ? "green" : "default"}>{active ? "Đang hoạt động" : "Đã vô hiệu hóa"}</Tag>,
    },
    {
      title: "",
      key: "actions",
      render: (_, record) => (
        <Button type="link" onClick={() => setSelectedUserId(record.user_id)}>
          Xem chi tiết
        </Button>
      ),
    },
  ];

  return (
    <Card>
      <Space style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }} wrap>
        <Space>
          <Input
            placeholder="Tìm theo tên hoặc mã số"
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
            placeholder="Trạng thái"
            style={{ width: 180 }}
            onChange={(v) => {
              setPage(1);
              setIsActiveFilter(v === undefined ? undefined : v === "true");
            }}
            options={[
              { value: "true", label: "Đang hoạt động" },
              { value: "false", label: "Đã vô hiệu hóa" },
            ]}
          />
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setEnrollOpen(true)}>
          Đăng ký người dùng
        </Button>
      </Space>

      <Typography.Text type="secondary">Tổng {total} người dùng</Typography.Text>

      <Table<UserListItem>
        rowKey="user_id"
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

      <EnrollmentModal
        open={enrollOpen}
        onClose={() => setEnrollOpen(false)}
        onSuccess={() => {
          setEnrollOpen(false);
          fetchUsers();
        }}
      />

      <UserDetailDrawer
        userId={selectedUserId}
        onClose={() => setSelectedUserId(null)}
        onChanged={fetchUsers}
      />
    </Card>
  );
}
