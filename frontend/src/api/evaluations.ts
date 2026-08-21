import { apiClient } from "./client";

export interface EvaluationItem {
  evaluation_id: number; model_name: string; model_type: string; test_condition: string; status: string;
  avg_inference_time_ms: number | null; recall_score: number | null; f1_score: number | null;
  far: number | null; frr: number | null; fps: number | null;
}
export const listEvaluations = () => apiClient.get<{data: EvaluationItem[]}>("/evaluations").then(r => r.data.data);
export const importEvaluations = (artifact: "clean" | "mixed_hard") => apiClient.post("/evaluations/import", null, {params: {artifact}}).then(r => r.data);
export const createBenchmark = (report_name: string, evaluation_ids: number[]) => apiClient.post("/benchmarks", {report_name, evaluation_ids}).then(r => r.data);
