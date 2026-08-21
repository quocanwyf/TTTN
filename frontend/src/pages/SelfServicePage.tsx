import { CheckCircleOutlined, LoadingOutlined } from "@ant-design/icons";
import { Alert, Button, Card, Col, Form, Input, Layout, message, Progress, Row, Typography } from "antd";
import { useState, useRef, useCallback, useEffect } from "react";
import Webcam from "react-webcam";
import { submitEnrollmentRequest, verifyInvitation, type InvitationIdentity } from "../api/enrollmentRequests";
import { extractErrorMessage } from "../api/errors";
import PaperGrain from "../components/PaperGrain";
import { useFaceLandmarker, type HeadPose } from "../hooks/useFaceLandmarker";

type LivenessStep = "FRONT" | "LEFT" | "RIGHT" | "UP" | "DOWN" | "DONE";

const STEPS: { key: LivenessStep; label: string; instruction: string }[] = [
  { key: "FRONT", label: "Nhìn thẳng", instruction: "Vui lòng nhìn thẳng vào camera" },
  { key: "LEFT", label: "Quay trái", instruction: "Từ từ quay mặt sang trái" },
  { key: "RIGHT", label: "Quay phải", instruction: "Từ từ quay mặt sang phải" },
  { key: "UP", label: "Ngước lên", instruction: "Từ từ ngước mặt lên trên" },
  { key: "DOWN", label: "Cúi xuống", instruction: "Từ từ cúi mặt xuống dưới" },
  { key: "DONE", label: "Hoàn tất", instruction: "Thu thập khuôn mặt thành công!" },
];

export default function SelfServicePage() {
  const [form] = Form.useForm();
  const [capturedFiles, setCapturedFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const token = new URLSearchParams(window.location.search).get("token") ?? "";
  const [identity, setIdentity] = useState<InvitationIdentity | null>(null);
  const [invitationError, setInvitationError] = useState("");
  
  // Liveness state
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [progress, setProgress] = useState(0); // 0-100 cho bước hiện tại
  const [isCapturing, setIsCapturing] = useState(false);

  const webcamRef = useRef<Webcam>(null);
  const reqAnimRef = useRef<number | null>(null);
  const lastTimeRef = useRef<number>(0);
  const holdStartRef = useRef<number>(0);
  
  const { isReady, isLoading, error, estimatePose } = useFaceLandmarker();

  const currentStep = STEPS[currentStepIndex];

  useEffect(() => {
    if (!token) { setInvitationError("Liên kết đăng ký thiếu mã lời mời."); return; }
    verifyInvitation(token).then((value) => { setIdentity(value); form.setFieldsValue(value); })
      .catch((err) => setInvitationError(extractErrorMessage(err, "Lời mời không hợp lệ hoặc đã hết hạn")));
  }, [form, token]);

  // Logic kiểm tra góc quay
  const checkPose = useCallback((pose: HeadPose, step: LivenessStep): boolean => {
    switch (step) {
      case "FRONT": return Math.abs(pose.yaw) < 10 && Math.abs(pose.pitch) < 10;
      case "LEFT": return pose.yaw > 20; // Quay màn hình (mirror)
      case "RIGHT": return pose.yaw < -20;
      case "UP": return pose.pitch > 15; // Phụ thuộc ma trận, thường ngước lên pitch dương hoặc âm
      case "DOWN": return pose.pitch < -10;
      default: return false;
    }
  }, []);

  const captureFrame = useCallback(() => {
    const imageSrc = webcamRef.current?.getScreenshot();
    if (!imageSrc) return;
    fetch(imageSrc)
      .then((res) => res.blob())
      .then((blob) => {
        const file = new File([blob], `capture-${currentStep.key}-${Date.now()}.jpg`, { type: "image/jpeg" });
        setCapturedFiles((prev) => [...prev, file]);
      });
  }, [currentStep.key]);

  const processFrame = useCallback(() => {
    const video = webcamRef.current?.video;
    if (video && video.readyState >= 2 && isReady && !isCapturing && currentStep.key !== "DONE") {
      const timeNow = performance.now();
      if (timeNow - lastTimeRef.current > 100) { // ~10 fps for pose estimation
        lastTimeRef.current = timeNow;
        const pose = estimatePose(video, timeNow);
        
        if (pose) {
          const isCorrect = checkPose(pose, currentStep.key);
          if (isCorrect) {
            if (holdStartRef.current === 0) holdStartRef.current = timeNow;
            const heldFor = timeNow - holdStartRef.current;
            const targetHold = currentStep.key === "FRONT" ? 1500 : 800; // Nhìn thẳng giữ 1.5s, các góc khác 0.8s
            setProgress(Math.min(100, (heldFor / targetHold) * 100));

            if (heldFor >= targetHold) {
              // Thành công bước này
              captureFrame();
              setIsCapturing(true);
              setTimeout(() => {
                setProgress(0);
                holdStartRef.current = 0;
                setCurrentStepIndex((prev) => prev + 1);
                setIsCapturing(false);
              }, 500); // Đợi nửa giây rồi sang bước tiếp
            }
          } else {
            holdStartRef.current = 0;
            setProgress(0);
          }
        } else {
          holdStartRef.current = 0;
          setProgress(0);
        }
      }
    }
    reqAnimRef.current = requestAnimationFrame(processFrame);
  }, [isReady, isCapturing, currentStep.key, estimatePose, checkPose, captureFrame]);

  useEffect(() => {
    if (isReady && currentStep.key !== "DONE") {
      reqAnimRef.current = requestAnimationFrame(processFrame);
    }
    return () => {
      if (reqAnimRef.current) cancelAnimationFrame(reqAnimRef.current);
    };
  }, [isReady, currentStep.key, processFrame]);

  async function handleSubmit() {
    await form.validateFields();
    if (capturedFiles.length < 5) {
      message.warning("Vui lòng hoàn thành quá trình quét khuôn mặt (5 góc độ).");
      return;
    }

    setSubmitting(true);
    try {
      await submitEnrollmentRequest({
        token,
        images: capturedFiles,
      });
      setSuccess(true);
      message.success("Đã gửi yêu cầu đăng ký thành công!");
    } catch (err) {
      message.error(extractErrorMessage(err, "Đăng ký thất bại"));
    } finally {
      setSubmitting(false);
    }
  }

  if (success) {
    return (
      <Layout style={{ minHeight: "100vh", justifyContent: "center", alignItems: "center" }}>
        <PaperGrain />
        <Card style={{ width: 400, textAlign: "center", borderRadius: 24 }}>
          <CheckCircleOutlined style={{ fontSize: 64, color: "var(--color-success)", marginBottom: 16 }} />
          <Typography.Title level={3} style={{ color: "var(--color-success)" }}>Gửi Thành Công</Typography.Title>
          <Typography.Paragraph>
            Yêu cầu cấp phát tài khoản của bạn đã được gửi. Vui lòng chờ ban quản lý tòa nhà phê duyệt.
          </Typography.Paragraph>
          <Typography.Text type="secondary">Lời mời đã được sử dụng và không thể đăng ký lại.</Typography.Text>
        </Card>
      </Layout>
    );
  }

  return (
    <Layout style={{ minHeight: "100vh", display: "flex", alignItems: "center", padding: "24px 16px" }}>
      <PaperGrain />
      <Card style={{ width: "100%", maxWidth: 900, margin: "auto", borderRadius: 24 }}>
        <Typography.Title level={2} style={{ textAlign: "center", marginBottom: 8, fontFamily: "var(--font-heading)" }}>
          Đăng Ký Khuôn Mặt
        </Typography.Title>
        <Typography.Paragraph type="secondary" style={{ textAlign: "center", marginBottom: 32 }}>
          Dịch vụ tự động dành cho Cư dân & Nhân viên Tòa nhà.
        </Typography.Paragraph>
        {invitationError && <Alert type="error" showIcon message={invitationError} style={{ marginBottom: 24 }} />}

        <Row gutter={32}>
          <Col xs={24} md={12}>
            <Form form={form} layout="vertical" onFinish={handleSubmit} disabled={!identity}>
              <Form.Item name="full_name" label="Họ và tên" rules={[{ required: true, max: 100 }]}>
                <Input readOnly size="large" />
              </Form.Item>
              <Form.Item name="user_code" label="Mã định danh (CCCD/Mã NV/Căn hộ)" rules={[{ required: true, max: 30 }]}>
                <Input readOnly size="large" />
              </Form.Item>
              <Form.Item name="email" label="Email" rules={[{ type: "email", max: 100 }]}>
                <Input readOnly size="large" />
              </Form.Item>
              <Form.Item name="phone" label="Số điện thoại" rules={[{ max: 20 }]}>
                <Input readOnly size="large" />
              </Form.Item>
              <Form.Item name="role" label="Nhóm người dùng" rules={[{ required: true }]}>
                <Input readOnly size="large" />
              </Form.Item>
            </Form>
          </Col>
          
          <Col xs={24} md={12}>
            <div style={{ textAlign: "center", marginBottom: 16 }}>
              <Typography.Text strong style={{ fontSize: 16, color: currentStep.key === "DONE" ? "var(--color-success)" : "var(--color-primary)" }}>
                {currentStep.instruction}
              </Typography.Text>
            </div>

            <div style={{ position: "relative", width: "100%", aspectRatio: "3/4", borderRadius: 24, overflow: "hidden", background: "#f0f2f5", boxShadow: "inset 0 4px 12px rgba(0,0,0,0.05)" }}>
              {isLoading && (
                <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", zIndex: 10, background: "rgba(255,255,255,0.8)" }}>
                  <LoadingOutlined style={{ fontSize: 32, color: "var(--color-primary)", marginBottom: 12 }} />
                  <Typography.Text>Đang tải AI Model...</Typography.Text>
                </div>
              )}
              {error && (
                <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", zIndex: 10, background: "#fff", padding: 24, textAlign: "center" }}>
                  <Typography.Text type="danger">{error}</Typography.Text>
                </div>
              )}
              
              <Webcam
                audio={false}
                ref={webcamRef}
                screenshotFormat="image/jpeg"
                videoConstraints={{ facingMode: "user" }}
                style={{ width: "100%", height: "100%", objectFit: "cover", transform: "scaleX(-1)" }}
              />

              {/* Liveness Oval Guide */}
              {currentStep.key !== "DONE" && (
                <>
                  <div style={{
                    position: "absolute", top: "15%", left: "20%", right: "20%", bottom: "25%",
                    borderRadius: "50%",
                    boxShadow: "0 0 0 9999px rgba(255,255,255,0.7)", // Mờ bên ngoài
                    pointerEvents: "none",
                    transition: "all 0.3s ease",
                    border: progress === 100 ? "4px solid var(--color-success)" : "4px dashed var(--color-primary)",
                  }} />
                  <div style={{ position: "absolute", bottom: "10%", left: 0, right: 0, padding: "0 20%" }}>
                    <Progress percent={progress} showInfo={false} strokeColor="var(--color-primary)" trailColor="rgba(0,0,0,0.1)" />
                  </div>
                </>
              )}

              {currentStep.key === "DONE" && (
                <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "rgba(255,255,255,0.9)" }}>
                  <CheckCircleOutlined style={{ fontSize: 48, color: "var(--color-success)", marginBottom: 16 }} />
                  <Typography.Title level={4}>Hoàn tất quét khuôn mặt</Typography.Title>
                  <Typography.Text type="secondary">({capturedFiles.length}/5 ảnh đã chụp)</Typography.Text>
                </div>
              )}
            </div>

            <div style={{ display: "flex", justifyContent: "center", gap: 8, marginTop: 16 }}>
              {STEPS.map((s, idx) => (
                <div 
                  key={s.key} 
                  style={{ 
                    width: 12, height: 12, borderRadius: "50%", 
                    background: idx < currentStepIndex ? "var(--color-success)" : idx === currentStepIndex ? "var(--color-primary)" : "#e0e0e0",
                    transition: "background 0.3s"
                  }} 
                />
              ))}
            </div>
          </Col>
        </Row>

        <div style={{ marginTop: 40, textAlign: "center" }}>
          <Button 
            type="primary" 
            size="large" 
            loading={submitting} 
            disabled={!identity || currentStep.key !== "DONE"}
            onClick={handleSubmit}
            style={{ minWidth: 200, height: 48, borderRadius: 24, fontSize: 16 }}
          >
            {currentStep.key === "DONE" ? "Gửi Yêu Cầu Đăng Ký" : "Vui lòng hoàn thành quét mặt"}
          </Button>
        </div>
      </Card>
    </Layout>
  );
}
