import { useEffect, useRef, useState, useCallback } from "react";
import { FilesetResolver, FaceLandmarker } from "@mediapipe/tasks-vision";

export interface HeadPose {
  pitch: number; // Góc gập lên/xuống (lên < 0, xuống > 0)
  yaw: number;   // Góc quay trái/phải (trái < 0, phải > 0 - theo góc nhìn camera mirror)
  roll: number;  // Góc nghiêng đầu
}

export function useFaceLandmarker() {
  const [landmarker, setLandmarker] = useState<FaceLandmarker | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const runningModeRef = useRef<"VIDEO">("VIDEO");

  useEffect(() => {
    let isMounted = true;
    async function init() {
      try {
        const vision = await FilesetResolver.forVisionTasks(
          "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.3/wasm"
        );
        const lmd = await FaceLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
            delegate: "GPU",
          },
          runningMode: runningModeRef.current,
          outputFacialTransformationMatrixes: true,
          numFaces: 1,
        });

        if (isMounted) {
          setLandmarker(lmd);
          setIsLoading(false);
        }
      } catch (err: any) {
        if (isMounted) {
          setError(err.message || "Failed to load MediaPipe model");
          setIsLoading(false);
        }
      }
    }
    init();

    return () => {
      isMounted = false;
      // Note: we don't immediately close it here as it might still be initializing,
      // but in a real robust scenario we'd track the instance and close() it.
    };
  }, []);

  const estimatePose = useCallback((video: HTMLVideoElement, timestamp: number): HeadPose | null => {
    if (!landmarker) return null;
    
    const result = landmarker.detectForVideo(video, timestamp);
    if (!result || !result.facialTransformationMatrixes || result.facialTransformationMatrixes.length === 0) {
      return null;
    }

    const matrix = result.facialTransformationMatrixes[0].data;
    // Cột-major array: 
    // R11=m[0], R21=m[1], R31=m[2]
    // R12=m[4], R22=m[5], R32=m[6]
    // R13=m[8], R23=m[9], R33=m[10]

    // Pitch (Trục X)
    let pitch = Math.atan2(matrix[6], matrix[10]);
    // Yaw (Trục Y)
    let yaw = Math.atan2(-matrix[2], Math.sqrt(matrix[6] * matrix[6] + matrix[10] * matrix[10]));
    // Roll (Trục Z)
    let roll = Math.atan2(matrix[1], matrix[0]);

    // Chuyển sang độ
    const radToDeg = 180 / Math.PI;
    return {
      pitch: pitch * radToDeg,
      yaw: yaw * radToDeg,
      roll: roll * radToDeg,
    };
  }, [landmarker]);

  return { isReady: !isLoading && landmarker !== null, isLoading, error, estimatePose };
}
