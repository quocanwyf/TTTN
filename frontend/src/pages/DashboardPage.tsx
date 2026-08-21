import {
  Alert,
  Badge,
  Button,
  Card,
  Empty,
  List,
  Select,
  Space,
  Switch,
  Tag,
  Typography,
  message,
} from "antd";
import {
  ApiOutlined,
  DotChartOutlined,
  UnlockOutlined,
  UserOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { wsUrl } from "../api/client";
import { listCameras } from "../api/cameras";
import { getDashboardSummary, type DashboardSummary } from "../api/dashboard";
import { extractErrorMessage } from "../api/errors";
import type { CameraItem } from "../api/types";
import HourlyBarChart from "../components/charts/HourlyBarChart";

const FRAME_INTERVAL_MS = 350;
const JPEG_QUALITY = 0.7;
const MAX_BACKOFF_MS = 10000;
// Bật/tắt lật camera: đổi true -> false hoặc ngược lại
const MIRROR_PREVIEW = true;
const SOCKET_CLOSE_TIMEOUT_MS = 2000;

type WsStatus =
  | "idle"
  | "connecting"
  | "live"
  | "reconnecting"
  | "stopped"
  | "fatal";

interface RecognitionInfo {
  event: string;
  subject_type?: "user" | "visitor";
  subject_id?: number;
  full_name?: string | null;
  similarity?: number;
  cohort_z?: number | null;
  reason?: string;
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
  if (name === "NotFoundError" || name === "OverconstrainedError")
    return "Không tìm thấy webcam trên máy này.";
  if (name === "NotAllowedError" || name === "SecurityError")
    return "Trình duyệt chặn quyền truy cập webcam — hãy cấp quyền rồi thử lại.";
  if (name === "NotReadableError")
    return "Webcam đang được ứng dụng khác sử dụng.";
  return "Không truy cập được webcam.";
}

function backoffDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS);
}

function closeWebSocket(ws: WebSocket | null): Promise<void> {
  if (!ws || ws.readyState === WebSocket.CLOSED) return Promise.resolve();
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      resolve();
    };
    ws.addEventListener("close", finish, { once: true });
    try { ws.close(1000, "monitoring_stopped"); } catch { finish(); }
    window.setTimeout(finish, SOCKET_CLOSE_TIMEOUT_MS);
  });
}

/** Phát âm thanh bíp giả lập relay dùng Web Audio API */
function playBeep(freq = 880, duration = 120, times = 2) {
  try {
    const ctx = new AudioContext();
    for (let i = 0; i < times; i++) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.18, ctx.currentTime + i * 0.22);
      gain.gain.exponentialRampToValueAtTime(
        0.0001,
        ctx.currentTime + i * 0.22 + duration / 1000,
      );
      osc.start(ctx.currentTime + i * 0.22);
      osc.stop(ctx.currentTime + i * 0.22 + duration / 1000 + 0.05);
    }
    setTimeout(() => ctx.close(), (times * 0.22 + 0.5) * 1000);
  } catch {
    // Trình duyệt không hỗ trợ — bỏ qua
  }
}

/** Cắt ảnh snapshot khuôn mặt từ frame video hiện tại */
function captureFaceSnapshot(
  video: HTMLVideoElement,
  bbox: [number, number, number, number],
  mirror: boolean,
): string | null {
  try {
    const [x1, y1, x2, y2] = bbox;
    const pad = 20;
    const bx1 = mirror ? video.videoWidth - x2 - pad : x1 - pad;
    const by1 = Math.max(0, y1 - pad);
    const bw = Math.min(x2 - x1 + pad * 2, video.videoWidth - Math.max(0, bx1));
    const bh = Math.min(y2 - y1 + pad * 2, video.videoHeight - by1);

    const snap = document.createElement("canvas");
    snap.width = Math.max(1, bw);
    snap.height = Math.max(1, bh);
    const ctx = snap.getContext("2d");
    if (!ctx) return null;
    if (mirror) {
      ctx.translate(snap.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(
      video,
      mirror ? video.videoWidth - x2 - pad : x1 - pad,
      by1,
      bw,
      bh,
      0,
      0,
      bw,
      bh,
    );
    return snap.toDataURL("image/jpeg", 0.85);
  } catch {
    return null;
  }
}

/** Giai đoạn 5 — Dashboard: giám sát realtime. Camera capture chạy NGAY TẠI trình duyệt
 * (getUserMedia) rồi gửi frame JPEG qua /ws/recognition/{camera_id} — hiển thị video cục bộ
 * kèm overlay bbox/tên nhận diện, đồng thời lắng nghe /ws/dashboard/events để có feed sự
 * kiện access/unknown realtime (kể cả từ kết nối camera khác nếu có). AC#8: mất webcam
 * (getUserMedia lỗi / track 'ended') và mất WS đều tự thử kết nối lại theo backoff.
 *
 * Demo Mode (Phase 1.2): Backup khi ESP32-CAM không hoạt động. Khi bật, mỗi lần
 * ACCESS_GRANTED qua webcam sẽ hiển thị overlay "CỬA ĐÃ MỞ" + ảnh snapshot khuôn mặt
 * + âm thanh bíp giả lập relay. */
export default function DashboardPage() {
  const [cameras, setCameras] = useState<CameraItem[]>([]);
  const [cameraId, setCameraId] = useState<number | null>(null);
  const [monitoring, setMonitoring] = useState(false);
  const [lifecycleBusy, setLifecycleBusy] = useState(false);
  const [webcamError, setWebcamError] = useState<string | null>(null);
  const [recognitionStatus, setRecognitionStatus] = useState<WsStatus>("idle");
  const [dashboardStatus, setDashboardStatus] = useState<WsStatus>("idle");
  const [lastInfo, setLastInfo] = useState<RecognitionInfo | null>(null);
  const [feed, setFeed] = useState<FeedItem[]>([]);
  const [dbHealthy, setDbHealthy] = useState(true);

  // === Stats state ===
  const [stats, setStats] = useState<DashboardSummary | null>(null);

  // === Demo Mode state ===
  const [demoMode, setDemoMode] = useState(false);
  const demoModeRef = useRef(false);
  const [doorOpen, setDoorOpen] = useState(false);
  const [doorName, setDoorName] = useState<string | null>(null);
  const [faceSnapshot, setFaceSnapshot] = useState<string | null>(null);
  const doorTimerRef = useRef<number | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recognitionWsRef = useRef<WebSocket | null>(null);
  const dashboardWsRef = useRef<WebSocket | null>(null);
  const frameTimerRef = useRef<number | null>(null);
  const frameInFlightRef = useRef(false);
  const stopRequestedRef = useRef(false);
  const recognitionAttemptRef = useRef(0);
  const dashboardAttemptRef = useRef(0);
  const reconnectTimersRef = useRef<number[]>([]);
  const recognitionGenerationRef = useRef(0);
  const dashboardGenerationRef = useRef(0);
  const lifecycleBusyRef = useRef(false);

  useEffect(() => {
    listCameras()
      .then((list) => {
        setCameras(list);
        if (list.length > 0) setCameraId(list[0].camera_id);
      })
      .catch((err) =>
        message.error(
          extractErrorMessage(err, "Không tải được danh sách camera"),
        ),
      );

    getDashboardSummary().then(setStats).catch(() => {});
  }, []);

  /** Kích hoạt hiệu ứng Demo Mode khi cửa mở */
  const triggerDoorOpen = useCallback(
    (name: string | null, bbox?: [number, number, number, number]) => {
      if (doorTimerRef.current) window.clearTimeout(doorTimerRef.current);
      setDoorName(name);
      setDoorOpen(true);

      // Cắt ảnh snapshot khuôn mặt nếu có bbox
      if (bbox && videoRef.current) {
        const snap = captureFaceSnapshot(videoRef.current, bbox, MIRROR_PREVIEW);
        setFaceSnapshot(snap);
      } else {
        setFaceSnapshot(null);
      }

      // Âm thanh bíp × 2 (giả lập relay nhảy 2 lần)
      playBeep(880, 120, 2);

      // Tắt overlay sau 3 giây
      doorTimerRef.current = window.setTimeout(() => {
        setDoorOpen(false);
      }, 3000);
    },
    [],
  );

  const pushFeed = useCallback(
    (text: string, tone: FeedItem["tone"] = "default") => {
      setFeed((cur) =>
        [
          {
            key: `${Date.now()}-${Math.random()}`,
            time: dayjs().format("HH:mm:ss"),
            text,
            tone,
          },
          ...cur,
        ].slice(0, 30),
      );
    },
    [],
  );

  const drawOverlay = useCallback((info: RecognitionInfo | null) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!info?.bbox) return;

    const [x1, y1, x2, y2] = info.bbox;
    const boxX1 = MIRROR_PREVIEW ? canvas.width - x2 : x1;
    const boxX2 = MIRROR_PREVIEW ? canvas.width - x1 : x2;
    const isUnknown = info.event === "unknown";
    const isDenied = info.event === "denied";
    const color = isUnknown || isDenied
      ? "#e34948"
      : info.confirmed
        ? "#2D3A31"
        : "#C27B66";
    ctx.strokeStyle = color;
    ctx.lineWidth = 3;
    ctx.strokeRect(boxX1, y1, boxX2 - boxX1, y2 - y1);

    const label = isUnknown
      ? `Unknown (${(info.det_score ?? 0).toFixed(2)})`
      : `${isDenied ? "TỪ CHỐI · " : ""}${info.full_name ?? `${info.subject_type ?? "subject"}_id=${info.subject_id}`} (${(info.similarity ?? 0).toFixed(2)})`;
    ctx.font = "bold 14px 'Source Sans 3', system-ui, sans-serif";
    const textWidth = ctx.measureText(label).width;
    ctx.fillStyle = color;
    ctx.fillRect(boxX1, Math.max(0, y1 - 24), textWidth + 10, 24);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(label, boxX1 + 5, Math.max(16, y1 - 6));
  }, []);

  const clearAllReconnectTimers = useCallback(() => {
    reconnectTimersRef.current.forEach((id) => window.clearTimeout(id));
    reconnectTimersRef.current = [];
  }, []);

  const connectDashboardEvents = useCallback(() => {
    const generation = ++dashboardGenerationRef.current;
    dashboardWsRef.current?.close();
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
          pushFeed(
            `${msg.full_name ?? `user #${msg.user_id}`} — ${msg.direction === "IN" ? "VÀO" : "RA"}`,
            "success",
          );
          getDashboardSummary().then(setStats).catch(() => setDbHealthy(false));
        } else if (msg.type === "unknown") {
          pushFeed("Phát hiện người lạ (Unknown)", "warning");
        } else if (msg.type === "camera_status") {
          pushFeed(
            `Camera #${msg.camera_id} → ${msg.status}`,
            msg.status === "ERROR" ? "error" : "default",
          );
        } else if (msg.type === "db_status") {
          setDbHealthy(msg.healthy);
          pushFeed(
            msg.healthy
              ? "Cơ sở dữ liệu đã kết nối lại"
              : "Mất kết nối cơ sở dữ liệu — tạm dừng ghi log AccessLog/UnknownLog",
            "error",
          );
        }
      } catch {
        // bỏ qua message không parse được
      }
    };
    ws.onclose = () => {
      if (dashboardGenerationRef.current !== generation) return;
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
    if (
      !ws ||
      ws.readyState !== WebSocket.OPEN ||
      ws.bufferedAmount > 0 ||
      frameInFlightRef.current ||
      stopRequestedRef.current ||
      !video ||
      video.videoWidth === 0
    )
      return;

    const capture = document.createElement("canvas");
    capture.width = video.videoWidth;
    capture.height = video.videoHeight;
    const ctx = capture.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);
    frameInFlightRef.current = true;
    capture.toBlob(
      (blob) => {
        if (
          blob &&
          !stopRequestedRef.current &&
          recognitionWsRef.current === ws &&
          ws.readyState === WebSocket.OPEN
        ) {
          ws.send(blob);
        } else {
          frameInFlightRef.current = false;
        }
      },
      "image/jpeg",
      JPEG_QUALITY,
    );
  }, []);

  const connectRecognition = useCallback(
    (camId: number) => {
      const generation = ++recognitionGenerationRef.current;
      recognitionWsRef.current?.close();
      setRecognitionStatus("connecting");
      const ws = new WebSocket(wsUrl(`/ws/recognition/${camId}`));
      recognitionWsRef.current = ws;
      let fatal = false;

      ws.onopen = () => {
        recognitionAttemptRef.current = 0;
        setRecognitionStatus("live");
        if (frameTimerRef.current) window.clearInterval(frameTimerRef.current);
        frameTimerRef.current = window.setInterval(
          sendFrame,
          FRAME_INTERVAL_MS,
        );
      };
      ws.onmessage = (ev) => {
        frameInFlightRef.current = false;
        try {
          const msg = JSON.parse(ev.data) as RecognitionInfo;
          if ((msg as { event: string }).event === "error") {
            fatal = true;
            message.error("Lỗi kết nối nhận diện");
            return;
          }
          setLastInfo(msg);
          drawOverlay(msg);

          // Demo Mode: kích hoạt overlay cửa mở khi có ACCESS_GRANTED confirmed
          if (
            demoModeRef.current &&
            msg.event === "match" &&
            msg.confirmed === true
          ) {
            triggerDoorOpen(msg.full_name ?? null, msg.bbox);
          }
        } catch {
          // bỏ qua
        }
      };
      ws.onclose = () => {
        frameInFlightRef.current = false;
        if (recognitionGenerationRef.current !== generation) return;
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
    [drawOverlay, sendFrame, triggerDoorOpen],
  );

  const startWebcam = useCallback(async (): Promise<boolean> => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480 },
      });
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

  const stopMonitoring = useCallback(async () => {
    stopRequestedRef.current = true;
    lifecycleBusyRef.current = true;
    setLifecycleBusy(true);
    recognitionGenerationRef.current += 1;
    dashboardGenerationRef.current += 1;
    clearAllReconnectTimers();
    if (frameTimerRef.current) {
      window.clearInterval(frameTimerRef.current);
      frameTimerRef.current = null;
    }
    frameInFlightRef.current = false;
    const recognitionWs = recognitionWsRef.current;
    const dashboardWs = dashboardWsRef.current;
    recognitionWsRef.current = null;
    dashboardWsRef.current = null;
    await Promise.all([closeWebSocket(recognitionWs), closeWebSocket(dashboardWs)]);
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    drawOverlay(null);
    setMonitoring(false);
    setRecognitionStatus("idle");
    setDashboardStatus("idle");
    setLastInfo(null);
    setDoorOpen(false);
    setFaceSnapshot(null);
    lifecycleBusyRef.current = false;
    setLifecycleBusy(false);
  }, [clearAllReconnectTimers, drawOverlay]);

  const startMonitoring = useCallback(async () => {
    if (lifecycleBusyRef.current || monitoring) return;
    if (cameraId === null) {
      message.warning("Chưa có camera nào để giám sát");
      return;
    }
    lifecycleBusyRef.current = true;
    setLifecycleBusy(true);
    stopRequestedRef.current = false;
    recognitionAttemptRef.current = 0;
    dashboardAttemptRef.current = 0;
    setMonitoring(true);
    const ok = await startWebcam();
    if (!ok) {
      setMonitoring(false);
      lifecycleBusyRef.current = false;
      setLifecycleBusy(false);
      return;
    }
    connectRecognition(cameraId);
    connectDashboardEvents();
    lifecycleBusyRef.current = false;
    setLifecycleBusy(false);
  }, [cameraId, monitoring, startWebcam, connectRecognition, connectDashboardEvents]);

  useEffect(() => () => { void stopMonitoring(); }, [stopMonitoring]);

  const statusTag = useMemo(() => {
    const statusStyles: Record<string, React.CSSProperties> = {
      success:    { background: '#edf2ec', color: '#2D3A31', border: '1px solid #8C9A84' },
      warning:    { background: '#f9f0ea', color: '#8a4d35', border: '1px solid #C27B66' },
      error:      { background: '#fdf0ef', color: '#a33228', border: '1px solid #e05c5c' },
      default:    { background: '#F2F0EB', color: '#6B7A6E', border: '1px solid #E6E2DA' },
      processing: { background: '#e6f0e6', color: '#2D3A31', border: '1px solid #8C9A84' },
    };
    const map: Record<WsStatus, { tone: string; label: string }> = {
      idle:         { tone: "default",    label: "Chưa kết nối" },
      connecting:   { tone: "processing", label: "Đang kết nối..." },
      live:         { tone: "success",    label: "Trực tiếp" },
      reconnecting: { tone: "warning",    label: "Đang thử kết nối lại..." },
      stopped:      { tone: "default",    label: "Đã dừng" },
      fatal:        { tone: "error",      label: "Lỗi" },
    };
    const s = map[recognitionStatus];
    return <Tag style={{ borderRadius: 9999, ...statusStyles[s.tone] }}>{s.label}</Tag>;
  }, [recognitionStatus]);

  return (
    <Space orientation="vertical" size={16} style={{ width: "100%" }}>
      {stats && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 16 }}>
          <Card styles={{ body: { padding: 16 } }}>
            <div style={{ fontSize: 13, color: "var(--color-text-secondary)", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 8 }}>
              Lượt vào hôm nay
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, fontFamily: "var(--font-heading)", color: "var(--color-primary)" }}>
              {stats.today_in.toLocaleString()} <span style={{ fontSize: 16, fontWeight: 500, color: "var(--color-text-tertiary)" }}>lượt</span>
            </div>
          </Card>
          
          <Card styles={{ body: { padding: 16 } }}>
            <div style={{ fontSize: 13, color: "var(--color-text-secondary)", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 8 }}>
              Khách vãng lai đang trong tòa nhà
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, fontFamily: "var(--font-heading)", color: "var(--color-primary)" }}>
              {stats.visitors_inside.toLocaleString()} <span style={{ fontSize: 16, fontWeight: 500, color: "var(--color-text-tertiary)" }}>khách</span>
            </div>
          </Card>
        </div>
      )}

      {stats && stats.hourly.length > 0 && (
        <Card title={<h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>Biểu đồ lưu lượng trong ngày</h3>}>
          <HourlyBarChart data={stats.hourly} />
        </Card>
      )}

      {!dbHealthy && (
        <Alert
          type="error"
          showIcon
          message="Mất kết nối cơ sở dữ liệu — nhận diện vẫn chạy nhưng tạm ngừng ghi log AccessLog/UnknownLog."
        />
      )}
      {webcamError && <Alert type="warning" showIcon message={webcamError} />}

      {/* ===== CAMERA CARD ===== */}
      <Card
        title={
          <Space>
            <h2 style={{ fontFamily: "var(--font-heading)", fontSize: 24, fontWeight: 700, margin: 0 }}>
              Giám sát <em style={{ fontStyle: "italic", color: "var(--color-sage)" }}>realtime</em>
            </h2>
            {statusTag}
          </Space>
        }
        extra={
          <Space wrap>
            {/* Demo Mode Toggle */}
            <Space size={6}>
              <ApiOutlined style={{ color: demoMode ? "#2D3A31" : "#9aaa9d", fontSize: 15 }} />
              <Typography.Text style={{ fontSize: 13, color: demoMode ? "#2D3A31" : "#9aaa9d", fontWeight: 500 }}>
                Demo Mode
              </Typography.Text>
              <Switch
                size="small"
                checked={demoMode}
                onChange={(v) => {
                  demoModeRef.current = v;
                  setDemoMode(v);
                  if (!v) { setDoorOpen(false); setFaceSnapshot(null); }
                }}
                style={{ background: demoMode ? "#2D3A31" : undefined }}
              />
            </Space>

            <Select<number>
              style={{ width: 200 }}
              value={cameraId ?? undefined}
              disabled={monitoring}
              options={cameras.map((c) => ({
                value: c.camera_id,
                label: c.camera_name,
              }))}
              onChange={setCameraId}
              placeholder="Chọn camera"
            />
            {!monitoring ? (
              <Button
                type="primary"
                onClick={startMonitoring}
                loading={lifecycleBusy}
                disabled={cameraId === null}
                style={{ borderRadius: 9999, fontWeight: 500, height: 40, paddingInline: 20 }}
              >
                Bắt đầu giám sát
              </Button>
            ) : (
              <Button
                danger
                onClick={stopMonitoring}
                loading={lifecycleBusy}
                style={{ borderRadius: 9999, height: 40, paddingInline: 20 }}
              >
                Dừng
              </Button>
            )}
          </Space>
        }
      >
        <div style={{ display: "flex", gap: 24, alignItems: "flex-start", flexWrap: "wrap" }}>
          {/* Camera preview */}
          <div
            className="camera-arch"
            style={{
              position: "relative",
              flex: "1 1 400px",
              minWidth: 280,
              maxWidth: 640,
              margin: "0 auto",
              minHeight: monitoring ? undefined : 300,
            }}
          >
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
              style={{
                display: "block",
                width: "100%",
                height: "auto",
                transform: MIRROR_PREVIEW ? "scaleX(-1)" : "none",
              }}
            />
            <canvas
              ref={canvasRef}
              width={640}
              height={480}
              style={{
                position: "absolute",
                inset: 0,
                width: "100%",
                height: "100%",
              }}
            />

            {/* Placeholder khi chưa giám sát */}
            {!monitoring && (
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 8,
                  background: "#F2F0EB",
                }}
              >
                <DotChartOutlined style={{ fontSize: 36, color: "#9aaa9d" }} />
                <Typography.Text style={{ color: "#9aaa9d", fontSize: 13 }}>
                  Bấm "Bắt đầu giám sát" để mở webcam
                </Typography.Text>
              </div>
            )}

            {/* ===== DEMO MODE: DOOR OPEN OVERLAY ===== */}
            {demoMode && doorOpen && (
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 12,
                  background: "rgba(45, 58, 49, 0.88)",
                  backdropFilter: "blur(4px)",
                  borderRadius: "inherit",
                  animation: "doorFadeIn 0.35s ease-out",
                  zIndex: 10,
                }}
              >
                <div
                  style={{
                    width: 72,
                    height: 72,
                    borderRadius: "50%",
                    background: "#8C9A84",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    boxShadow: "0 0 0 12px rgba(140,154,132,0.25)",
                    animation: "pulseRing 1s ease-out infinite",
                  }}
                >
                  <UnlockOutlined style={{ fontSize: 32, color: "#FFFFFF" }} />
                </div>
                <div style={{ textAlign: "center" }}>
                  <div
                    style={{
                      fontFamily: "var(--font-heading)",
                      fontSize: 28,
                      fontWeight: 700,
                      color: "#FFFFFF",
                      letterSpacing: "0.03em",
                    }}
                  >
                    ✅ CỬA ĐÃ MỞ
                  </div>
                  {doorName && (
                    <div style={{ color: "#c8d4c9", fontSize: 15, marginTop: 4 }}>
                      Xin chào, <strong style={{ color: "#DCCFC2" }}>{doorName}</strong>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* ===== DEMO MODE: Info panel bên phải ===== */}
          {demoMode && (
            <div
              style={{
                flex: "0 0 200px",
                display: "flex",
                flexDirection: "column",
                gap: 16,
              }}
            >
              {/* Badge trạng thái Demo */}
              <div
                style={{
                  borderRadius: 16,
                  border: "1px solid #E6E2DA",
                  padding: "14px 16px",
                  background: "#F9F8F4",
                  textAlign: "center",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 6, marginBottom: 4 }}>
                  <Badge status={doorOpen ? "success" : "default"} />
                  <Typography.Text style={{ fontSize: 12, color: "#6B7A6E", fontWeight: 500, textTransform: "uppercase", letterSpacing: "0.08em" }}>
                    Trạng thái cửa
                  </Typography.Text>
                </div>
                <div style={{
                  fontFamily: "var(--font-heading)",
                  fontSize: 18,
                  fontWeight: 700,
                  color: doorOpen ? "#2D3A31" : "#9aaa9d",
                  transition: "color 0.3s ease-out",
                }}>
                  {doorOpen ? "MỞ" : "ĐÓNG"}
                </div>
              </div>

              {/* Snapshot khuôn mặt */}
              <div
                style={{
                  borderRadius: 16,
                  border: "1px solid #E6E2DA",
                  padding: 12,
                  background: "#F9F8F4",
                  textAlign: "center",
                }}
              >
                <div style={{ fontSize: 12, color: "#6B7A6E", fontWeight: 500, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 10 }}>
                  Nhận diện gần nhất
                </div>
                {faceSnapshot ? (
                  <img
                    src={faceSnapshot}
                    alt="Face snapshot"
                    style={{
                      width: "100%",
                      borderRadius: 12,
                      border: "2px solid #8C9A84",
                      objectFit: "cover",
                      aspectRatio: "1 / 1",
                      display: "block",
                    }}
                  />
                ) : (
                  <div
                    style={{
                      width: "100%",
                      aspectRatio: "1 / 1",
                      borderRadius: 12,
                      background: "#F2F0EB",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <UserOutlined style={{ fontSize: 32, color: "#DCCFC2" }} />
                  </div>
                )}
                {doorName && faceSnapshot && (
                  <Typography.Text style={{ display: "block", marginTop: 8, fontSize: 13, color: "#2D3A31", fontWeight: 600 }}>
                    {doorName}
                  </Typography.Text>
                )}
              </div>

              {/* Ghi chú Demo Mode */}
              <div style={{
                borderRadius: 12,
                background: "#F2F0EB",
                padding: "10px 12px",
                fontSize: 12,
                color: "#6B7A6E",
                lineHeight: 1.5,
              }}>
                <ApiOutlined style={{ marginRight: 4 }} />
                Backup demo khi ESP32-CAM không khả dụng. Nhận diện qua webcam máy tính.
              </div>
            </div>
          )}
        </div>

        {/* Recognition last-info tag (non-demo) */}
        {lastInfo && !demoMode && (
          <Typography.Paragraph style={{ marginTop: 12, textAlign: "center" }}>
            {lastInfo.event === "match" &&
              (lastInfo.confirmed ? (
                <Tag style={{ borderRadius: 9999, background: '#edf2ec', color: '#2D3A31', border: '1px solid #8C9A84' }}>
                  CONFIRMED: {lastInfo.full_name ?? lastInfo.subject_id}
                </Tag>
              ) : (
                <Tag style={{ borderRadius: 9999, background: '#f9f0ea', color: '#8a4d35', border: '1px solid #C27B66' }}>
                  Đang xác nhận: {lastInfo.full_name ?? lastInfo.subject_id}
                </Tag>
              ))}
            {lastInfo.event === "unknown" && <Tag style={{ borderRadius: 9999, background: '#fdf0ef', color: '#a33228', border: '1px solid #e05c5c' }}>Unknown</Tag>}
            {lastInfo.event === "denied" && <Tag style={{ borderRadius: 9999, background: '#fdf0ef', color: '#a33228', border: '1px solid #e05c5c' }}>TỪ CHỐI: {lastInfo.full_name ?? lastInfo.subject_id}</Tag>}
            {lastInfo.event === "no_face" && <Tag style={{ borderRadius: 9999 }}>Không thấy khuôn mặt</Tag>}
          </Typography.Paragraph>
        )}
      </Card>

      {/* ===== FEED CARD ===== */}
      <Card
        title={
          <Space>
            <h2 style={{ fontFamily: "var(--font-heading)", fontSize: 24, fontWeight: 700, margin: 0 }}>
              Sự kiện <em style={{ fontStyle: "italic", color: "var(--color-sage)" }}>realtime</em>
            </h2>
            <Badge
              status={dashboardStatus === "live" ? "success" : "default"}
            />
          </Space>
        }
      >
        {feed.length === 0 ? (
          <Empty description="Chưa có sự kiện nào" />
        ) : (
          <List
            size="small"
            dataSource={feed}
            renderItem={(item) => {
              const toneColor =
                item.tone === "error"   ? "#a33228" :
                item.tone === "warning" ? "#8a4d35" :
                item.tone === "success" ? "#2D3A31"  :
                                          "#6B7A6E";
              return (
                <List.Item style={{ padding: 0, border: "none" }}>
                  <div style={{
                    borderRadius:  16,
                    background:    '#F2F0EB',
                    padding:       '12px 16px',
                    marginBottom:  8,
                    display:       'flex',
                    gap:           12,
                    alignItems:    'flex-start',
                    width:         '100%',
                    transition:    'background 0.3s ease-out',
                  }}>
                    <span style={{ color: '#9aaa9d', fontSize: 12, minWidth: 60, fontVariantNumeric: 'tabular-nums' }}>
                      {item.time}
                    </span>
                    <span style={{ color: toneColor, flex: 1, fontWeight: item.tone !== "default" ? 500 : 400 }}>
                      {item.text}
                    </span>
                  </div>
                </List.Item>
              );
            }}
          />
        )}
      </Card>

      {/* Keyframe animations */}
      <style>{`
        @keyframes doorFadeIn {
          from { opacity: 0; transform: scale(0.97); }
          to   { opacity: 1; transform: scale(1); }
        }
        @keyframes pulseRing {
          0%   { box-shadow: 0 0 0 0 rgba(140,154,132,0.5); }
          70%  { box-shadow: 0 0 0 16px rgba(140,154,132,0); }
          100% { box-shadow: 0 0 0 0 rgba(140,154,132,0); }
        }
      `}</style>
    </Space>
  );
}
