import { Alert, Badge, Button, Card, Empty, List, Select, Space, Tag, Typography, message } from "antd";
import dayjs from "dayjs";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { wsUrl } from "../api/client";
import { listCameras } from "../api/cameras";
import { extractErrorMessage } from "../api/errors";
import type { CameraItem } from "../api/types";

const FRAME_INTERVAL_MS = 350;
const JPEG_QUALITY = 0.7;
const MAX_BACKOFF_MS = 10000;

type WsStatus = "idle" | "connecting" | "live" | "reconnecting" | "stopped" | "fatal";

interface RecognitionInfo {
  event: string;
  user_id?: number;
  full_name?: string | null;
  similarity?: number;
  confirmed?: boolean;
  det_score?: number;
  bbox?: [number, number, number, number];
}

interface FeedItem {
  key: string;
  time: string;
  text: string;
  tone: "success" | "warning" | "error" | "default";
}

function describeGetUserMediaError(err: unknown): string {
  const name = err instanceof DOMException ? err.name : "";
  if (name === "NotFoundError" || name === "OverconstrainedError") return "Không tìm thấy webcam trên máy này.";
  if (name === "NotAllowedError" || name === "SecurityError") return "Trình duyệt chặn quyền truy cập webcam — hãy cấp quyền rồi thử lại.";
  if (name === "NotReadableError") return "Webcam đang được ứng dụng khác sử dụng.";
  return "Không truy cập được webcam.";
}

function backoffDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS);
}

/** Giai đoạn 5 — Dashboard: giám sát realtime. Camera capture chạy NGAY TẠI trình duyệt
 * (getUserMedia) rồi gửi frame JPEG qua /ws/recognition/{camera_id} — hiển thị video cục bộ
 * kèm overlay bbox/tên nhận diện, đồng thời lắng nghe /ws/dashboard/events để có feed sự
 * kiện access/unknown realtime (kể cả từ kết nối camera khác nếu có). AC#8: mất webcam
 * (getUserMedia lỗi / track 'ended') và mất WS đều tự thử kết nối lại theo backoff. */
export default function DashboardPage() {
  const [cameras, setCameras] = useState<CameraItem[]>([]);
  const [cameraId, setCameraId] = useState<number | null>(null);
  const [monitoring, setMonitoring] = useState(false);
  const [webcamError, setWebcamError] = useState<string | null>(null);
  const [recognitionStatus, setRecognitionStatus] = useState<WsStatus>("idle");
  const [dashboardStatus, setDashboardStatus] = useState<WsStatus>("idle");
  const [lastInfo, setLastInfo] = useState<RecognitionInfo | null>(null);
  const [feed, setFeed] = useState<FeedItem[]>([]);
  const [dbHealthy, setDbHealthy] = useState(true);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recognitionWsRef = useRef<WebSocket | null>(null);
  const dashboardWsRef = useRef<WebSocket | null>(null);
  const frameTimerRef = useRef<number | null>(null);
  const stopRequestedRef = useRef(false);
  const recognitionAttemptRef = useRef(0);
  const dashboardAttemptRef = useRef(0);
  const reconnectTimersRef = useRef<number[]>([]);

  useEffect(() => {
    listCameras()
      .then((list) => {
        setCameras(list);
        if (list.length > 0) setCameraId(list[0].camera_id);
      })
      .catch((err) => message.error(extractErrorMessage(err, "Không tải được danh sách camera")));
  }, []);

  const pushFeed = useCallback((text: string, tone: FeedItem["tone"] = "default") => {
    setFeed((cur) => [{ key: `${Date.now()}-${Math.random()}`, time: dayjs().format("HH:mm:ss"), text, tone }, ...cur].slice(0, 30));
  }, []);

  const drawOverlay = useCallback((info: RecognitionInfo | null) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!info?.bbox) return;

    const [x1, y1, x2, y2] = info.bbox;
    const isUnknown = info.event === "unknown";
    const color = isUnknown ? "#e34948" : info.confirmed ? "#0ca30c" : "#eda100";
    ctx.strokeStyle = color;
    ctx.lineWidth = 3;
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);

    const label = isUnknown
      ? `Unknown (${(info.det_score ?? 0).toFixed(2)})`
      : `${info.full_name ?? `user_id=${info.user_id}`} (${(info.similarity ?? 0).toFixed(2)})`;
    ctx.font = "16px system-ui, sans-serif";
    const textWidth = ctx.measureText(label).width;
    ctx.fillStyle = color;
    ctx.fillRect(x1, Math.max(0, y1 - 22), textWidth + 8, 22);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(label, x1 + 4, Math.max(14, y1 - 6));
  }, []);

  const clearAllReconnectTimers = useCallback(() => {
    reconnectTimersRef.current.forEach((id) => window.clearTimeout(id));
    reconnectTimersRef.current = [];
  }, []);

  const connectDashboardEvents = useCallback(() => {
    setDashboardStatus("connecting");
    const ws = new WebSocket(wsUrl("/ws/dashboard/events"));
    dashboardWsRef.current = ws;
    let fatal = false;

    ws.onopen = () => {
      dashboardAttemptRef.current = 0;
      setDashboardStatus("live");
    };
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.event === "error") {
          fatal = true;
          message.error(msg.message ?? "Lỗi kết nối Dashboard events");
          return;
        }
        if (msg.type === "access") {
          pushFeed(`${msg.full_name ?? `user #${msg.user_id}`} — ${msg.direction === "IN" ? "VÀO" : "RA"}`, "success");
        } else if (msg.type === "unknown") {
          pushFeed("Phát hiện người lạ (Unknown)", "warning");
        } else if (msg.type === "camera_status") {
          pushFeed(`Camera #${msg.camera_id} → ${msg.status}`, msg.status === "ERROR" ? "error" : "default");
        } else if (msg.type === "db_status") {
          setDbHealthy(msg.healthy);
          pushFeed(msg.healthy ? "Cơ sở dữ liệu đã kết nối lại" : "Mất kết nối cơ sở dữ liệu — tạm dừng ghi log", "error");
        }
      } catch {
        // bỏ qua message không parse được
      }
    };
    ws.onclose = () => {
      setDashboardStatus(fatal ? "fatal" : "reconnecting");
      if (fatal || stopRequestedRef.current) return;
      const delay = backoffDelay(dashboardAttemptRef.current++);
      const id = window.setTimeout(connectDashboardEvents, delay);
      reconnectTimersRef.current.push(id);
    };
    ws.onerror = () => ws.close();
  }, [pushFeed]);

  const sendFrame = useCallback(() => {
    const ws = recognitionWsRef.current;
    const video = videoRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN || !video || video.videoWidth === 0) return;

    const capture = document.createElement("canvas");
    capture.width = video.videoWidth;
    capture.height = video.videoHeight;
    const ctx = capture.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);
    capture.toBlob((blob) => blob && ws.readyState === WebSocket.OPEN && ws.send(blob), "image/jpeg", JPEG_QUALITY);
  }, []);

  const connectRecognition = useCallback(
    (camId: number) => {
      setRecognitionStatus("connecting");
      const ws = new WebSocket(wsUrl(`/ws/recognition/${camId}`));
      recognitionWsRef.current = ws;
      let fatal = false;

      ws.onopen = () => {
        recognitionAttemptRef.current = 0;
        setRecognitionStatus("live");
        if (frameTimerRef.current) window.clearInterval(frameTimerRef.current);
        frameTimerRef.current = window.setInterval(sendFrame, FRAME_INTERVAL_MS);
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.event === "error") {
            fatal = true;
            message.error(msg.message ?? "Lỗi kết nối nhận diện");
            return;
          }
          setLastInfo(msg);
          drawOverlay(msg);
        } catch {
          // bỏ qua
        }
      };
      ws.onclose = () => {
        if (frameTimerRef.current) {
          window.clearInterval(frameTimerRef.current);
          frameTimerRef.current = null;
        }
        drawOverlay(null);
        if (fatal || stopRequestedRef.current) {
          setRecognitionStatus(fatal ? "fatal" : "stopped");
          return;
        }
        setRecognitionStatus("reconnecting");
        const delay = backoffDelay(recognitionAttemptRef.current++);
        const id = window.setTimeout(() => connectRecognition(camId), delay);
        reconnectTimersRef.current.push(id);
      };
      ws.onerror = () => ws.close();
    },
    [drawOverlay, sendFrame],
  );

  const startWebcam = useCallback(async (): Promise<boolean> => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setWebcamError(null);
      stream.getVideoTracks()[0].addEventListener("ended", () => {
        if (stopRequestedRef.current) return;
        setWebcamError("Mất kết nối webcam — đang thử kết nối lại...");
        const id = window.setTimeout(() => {
          if (!stopRequestedRef.current) startWebcam();
        }, 2000);
        reconnectTimersRef.current.push(id);
      });
      return true;
    } catch (err) {
      setWebcamError(describeGetUserMediaError(err));
      return false;
    }
  }, []);

  const stopMonitoring = useCallback(() => {
    stopRequestedRef.current = true;
    clearAllReconnectTimers();
    if (frameTimerRef.current) window.clearInterval(frameTimerRef.current);
    recognitionWsRef.current?.close();
    dashboardWsRef.current?.close();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    drawOverlay(null);
    setMonitoring(false);
    setRecognitionStatus("idle");
    setDashboardStatus("idle");
    setLastInfo(null);
  }, [clearAllReconnectTimers, drawOverlay]);

  const startMonitoring = useCallback(async () => {
    if (cameraId === null) {
      message.warning("Chưa có camera nào để giám sát");
      return;
    }
    stopRequestedRef.current = false;
    recognitionAttemptRef.current = 0;
    dashboardAttemptRef.current = 0;
    setMonitoring(true);
    const ok = await startWebcam();
    if (!ok) {
      setMonitoring(false);
      return;
    }
    connectRecognition(cameraId);
    connectDashboardEvents();
  }, [cameraId, startWebcam, connectRecognition, connectDashboardEvents]);

  useEffect(() => stopMonitoring, []); // eslint-disable-line react-hooks/exhaustive-deps -- cleanup khi rời trang

  const statusTag = useMemo(() => {
    const map: Record<WsStatus, { color: string; label: string }> = {
      idle: { color: "default", label: "Chưa kết nối" },
      connecting: { color: "processing", label: "Đang kết nối..." },
      live: { color: "success", label: "Trực tiếp" },
      reconnecting: { color: "warning", label: "Đang thử kết nối lại..." },
      stopped: { color: "default", label: "Đã dừng" },
      fatal: { color: "error", label: "Lỗi" },
    };
    const s = map[recognitionStatus];
    return <Tag color={s.color}>{s.label}</Tag>;
  }, [recognitionStatus]);

  return (
    <Space orientation="vertical" size={16} style={{ width: "100%" }}>
      {!dbHealthy && (
        <Alert type="error" showIcon title="Mất kết nối cơ sở dữ liệu — nhận diện vẫn chạy nhưng tạm ngừng ghi log AccessLog/UnknownLog." />
      )}
      {webcamError && <Alert type="warning" showIcon title={webcamError} />}

      <Card
        title={
          <Space>
            <span>Giám sát realtime</span>
            {statusTag}
          </Space>
        }
        extra={
          <Space>
            <Select<number>
              style={{ width: 200 }}
              value={cameraId ?? undefined}
              disabled={monitoring}
              options={cameras.map((c) => ({ value: c.camera_id, label: c.camera_name }))}
              onChange={setCameraId}
              placeholder="Chọn camera"
            />
            {!monitoring ? (
              <Button type="primary" onClick={startMonitoring} disabled={cameraId === null}>
                Bắt đầu giám sát
              </Button>
            ) : (
              <Button danger onClick={stopMonitoring}>
                Dừng
              </Button>
            )}
          </Space>
        }
      >
        <div style={{ position: "relative", width: "100%", maxWidth: 640, background: "#000", margin: "0 auto", minHeight: monitoring ? undefined : 360 }}>
          <video
            ref={videoRef}
            muted
            playsInline
            onLoadedMetadata={() => {
              if (canvasRef.current && videoRef.current) {
                canvasRef.current.width = videoRef.current.videoWidth;
                canvasRef.current.height = videoRef.current.videoHeight;
              }
            }}
            style={{ display: "block", width: "100%", height: "auto" }}
          />
          <canvas
            ref={canvasRef}
            width={640}
            height={480}
            style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
          />
          {!monitoring && (
            <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Typography.Text style={{ color: "#fff" }}>Bấm "Bắt đầu giám sát" để mở webcam</Typography.Text>
            </div>
          )}
        </div>

        {lastInfo && (
          <Typography.Paragraph style={{ marginTop: 12, textAlign: "center" }}>
            {lastInfo.event === "match" &&
              (lastInfo.confirmed ? (
                <Tag color="green">CONFIRMED: {lastInfo.full_name ?? lastInfo.user_id}</Tag>
              ) : (
                <Tag color="gold">Đang xác nhận: {lastInfo.full_name ?? lastInfo.user_id}</Tag>
              ))}
            {lastInfo.event === "unknown" && <Tag color="red">Unknown</Tag>}
            {lastInfo.event === "no_face" && <Tag>Không thấy khuôn mặt</Tag>}
          </Typography.Paragraph>
        )}
      </Card>

      <Card title={<Space>Sự kiện realtime <Badge status={dashboardStatus === "live" ? "success" : "default"} /></Space>}>
        {feed.length === 0 ? (
          <Empty description="Chưa có sự kiện nào" />
        ) : (
          <List
            size="small"
            dataSource={feed}
            renderItem={(item) => (
              <List.Item>
                <Space>
                  <Typography.Text type="secondary">{item.time}</Typography.Text>
                  <Typography.Text type={item.tone === "error" ? "danger" : item.tone === "warning" ? "warning" : undefined}>
                    {item.text}
                  </Typography.Text>
                </Space>
              </List.Item>
            )}
          />
        )}
      </Card>
    </Space>
  );
}
