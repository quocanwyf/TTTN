import { ExperimentOutlined, ReloadOutlined } from "@ant-design/icons";
import { Button, Card, Flex, message, Select, Space, Table, Tag, Typography } from "antd";
import { useEffect, useMemo, useState, type Key } from "react";
import { createBenchmark, importEvaluations, listEvaluations, type EvaluationItem } from "../api/evaluations";
import { extractErrorMessage } from "../api/errors";
import { useAuthStore } from "../store/authStore";

const pct = (value: number | null) => value == null ? "—" : `${(value * 100).toFixed(2)}%`;
export default function EvaluationsPage() {
  const [rows, setRows] = useState<EvaluationItem[]>([]); const [condition, setCondition] = useState<string>();
  const [selected, setSelected] = useState<Key[]>([]); const [loading, setLoading] = useState(false);
  const admin = useAuthStore(s => s.admin);
  const load = async () => { setLoading(true); try { setRows(await listEvaluations()); } catch (e) { message.error(extractErrorMessage(e)); } finally { setLoading(false); } };
  useEffect(() => { void load(); }, []);
  const data = useMemo(() => condition ? rows.filter(r => r.test_condition === condition) : rows, [rows, condition]);
  const conditions = [...new Set(rows.map(r => r.test_condition))].map(value => ({value, label: value}));
  const doImport = async (artifact: "clean" | "mixed_hard") => { try { await importEvaluations(artifact); message.success(`Đã import ${artifact}`); await load(); } catch (e) { message.error(extractErrorMessage(e)); } };
  const benchmark = async () => { try { const r = await createBenchmark(`So sánh ${new Date().toLocaleString("vi-VN")}`, selected.map(Number)); message.success(`Đã tạo benchmark #${r.benchmark_id}`); } catch (e) { message.error(extractErrorMessage(e)); } };
  return <Space direction="vertical" size={20} style={{width:"100%"}}>
    <Flex justify="space-between" align="center" wrap><div><Typography.Title level={2} style={{margin:0}}>Đánh giá & Benchmark</Typography.Title><Typography.Text type="secondary">Đọc kết quả notebook đã tính trước; web không chạy training.</Typography.Text></div><Space><Button icon={<ReloadOutlined/>} onClick={() => void load()}>Làm mới</Button>{admin?.role === "super_admin" && <><Button onClick={() => void doImport("clean")}>Import clean</Button><Button onClick={() => void doImport("mixed_hard")}>Import mixed-hard</Button></>}</Space></Flex>
    <Card><Flex justify="space-between" wrap gap={12}><Select allowClear placeholder="Điều kiện" options={conditions} value={condition} onChange={setCondition} style={{minWidth:180}}/><Button type="primary" icon={<ExperimentOutlined/>} disabled={selected.length < 2} onClick={() => void benchmark()}>Tạo benchmark ({selected.length})</Button></Flex></Card>
    <Card><Table rowKey="evaluation_id" loading={loading} dataSource={data} rowSelection={{selectedRowKeys:selected,onChange:setSelected}} pagination={{pageSize:20}} columns={[
      {title:"Model",dataIndex:"model_name"},{title:"Điều kiện",dataIndex:"test_condition",render:v=><Tag>{v}</Tag>},{title:"F1 macro",dataIndex:"f1_score",render:pct,sorter:(a,b)=>(a.f1_score??0)-(b.f1_score??0)},
      {title:"Recall",dataIndex:"recall_score",render:pct},{title:"FAR",dataIndex:"far",render:pct},{title:"FRR",dataIndex:"frr",render:pct},{title:"Độ trễ (ms)",dataIndex:"avg_inference_time_ms",render:v=>v?.toFixed(2)??"—"},{title:"FPS",dataIndex:"fps",render:v=>v?.toFixed(1)??"—"},
    ]}/></Card></Space>;
}
