import { Card, Typography } from "antd";

interface PlaceholderPageProps {
  title: string;
  stage: string;
}

/** Trang giữ chỗ cho các module chưa triển khai — thay bằng UI thật ở giai đoạn tương ứng. */
export default function PlaceholderPage({ title, stage }: PlaceholderPageProps) {
  return (
    <Card>
      <Typography.Title level={4}>{title}</Typography.Title>
      <Typography.Paragraph type="secondary">
        Chưa triển khai — xem docs/08-ExecutionPlan.md ({stage}).
      </Typography.Paragraph>
    </Card>
  );
}
