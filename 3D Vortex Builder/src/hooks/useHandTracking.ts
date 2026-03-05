import { useRef, useCallback, useEffect } from "react";
import { Hands } from "@mediapipe/hands";
import type { Results } from "@mediapipe/hands";
import { Camera } from "@mediapipe/camera_utils";
import { useVoxelStore } from "../store/voxelStore";
import type { HandData } from "../store/voxelStore";

// Gesture detection thresholds
const CONFIG = {
  pinchThreshold: 0.055,
  smoothingFactor: 0.4,
  depthSmoothing: 0.1,
  GRAB_HOLD: 500,
  BUILD_HOLD: 500,
  ERASE_HOLD: 500,
  RESET_HOLD: 1000,
  ROTATE_HOLD: 1000,
};

interface GestureState {
  grabTimer: number;
  buildTimer: number;
  eraseTimer: number;
  resetTimer: number;
  rotateTimer: number;
  isBuilding: boolean;
  isGrabbing: boolean;
  isErasing: boolean;
  startPinchPos: [number, number, number] | null;
  activeAxis: "x" | "y" | "z" | null;
  grabOffset: [number, number, number];
  smoothedLandmarks: { Left: any[]; Right: any[] };
  lastTime: number;
}

export function useHandTracking(
  videoRef: React.RefObject<HTMLVideoElement | null>,
  canvasRef: React.RefObject<HTMLCanvasElement | null>,
) {
  const handsRef = useRef<Hands | null>(null);
  const cameraRef = useRef<Camera | null>(null);
  const onResultsRef = useRef<((results: Results) => void) | null>(null);

  const gestureState = useRef<GestureState>({
    grabTimer: 0,
    buildTimer: 0,
    eraseTimer: 0,
    resetTimer: 0,
    rotateTimer: 0,
    isBuilding: false,
    isGrabbing: false,
    isErasing: false,
    startPinchPos: null,
    activeAxis: null,
    grabOffset: [0, 0, 0],
    smoothedLandmarks: { Left: [], Right: [] },
    lastTime: performance.now(),
  });

  // Use getState() to avoid stale closure issues
  const store = useVoxelStore;

  const {
    setHands,
    setMode,
    setGestureProgress,
    setRotation,
    setPosition,
    addSketchVoxel,
    commitSketch,
    clearSketch,
    removeVoxel,
    resetAll,
  } = useVoxelStore();

  // Utility functions
  const getDist = (p1: any, p2: any) => {
    const dx = p1.x - p2.x;
    const dy = p1.y - p2.y;
    const dz = (p1.z || 0) - (p2.z || 0);
    return Math.sqrt(dx * dx + dy * dy + dz * dz);
  };

  const snapToGrid = (value: number, gridSize: number) => {
    return Math.round(value / gridSize) * gridSize;
  };

  const landmarkToWorld = (landmark: any): [number, number, number] => {
    return [
      (0.5 - landmark.x) * 25,
      (0.5 - landmark.y) * 18,
      -(landmark.z || 0) * 25,
    ];
  };

  const isFist = (hand: any[]) => {
    return (
      hand[8].y > hand[6].y &&
      hand[12].y > hand[10].y &&
      hand[16].y > hand[14].y
    );
  };

  const isPalm = (hand: any[]) => {
    return (
      hand[8].y < hand[6].y &&
      hand[12].y < hand[10].y &&
      hand[20].y < hand[18].y
    );
  };

  const isPinching = (hand: any[]) => {
    return getDist(hand[4], hand[8]) < CONFIG.pinchThreshold;
  };

  const isPointing = (hand: any[]) => {
    return hand[8].y < hand[6].y && hand[12].y > hand[10].y;
  };

  // Draw hand skeleton on canvas
  const drawHand = useCallback(
    (ctx: CanvasRenderingContext2D, landmarks: any[], label: string) => {
      const state = gestureState.current;

      // Smooth landmarks
      if (!state.smoothedLandmarks[label as "Left" | "Right"].length) {
        state.smoothedLandmarks[label as "Left" | "Right"] = landmarks.map(
          (p) => ({ ...p }),
        );
      } else {
        landmarks.forEach((p, i) => {
          const smoothed = state.smoothedLandmarks[label as "Left" | "Right"];
          smoothed[i].x += (p.x - smoothed[i].x) * CONFIG.smoothingFactor;
          smoothed[i].y += (p.y - smoothed[i].y) * CONFIG.smoothingFactor;
          smoothed[i].z += (p.z - smoothed[i].z) * CONFIG.depthSmoothing;
        });
      }

      const pts = state.smoothedLandmarks[label as "Left" | "Right"];
      const color = label === "Left" ? "#ff6600" : "#00f0ff";

      const CONNECTIONS = [
        [0, 1],
        [1, 2],
        [2, 3],
        [3, 4],
        [0, 5],
        [5, 6],
        [6, 7],
        [7, 8],
        [9, 10],
        [10, 11],
        [11, 12],
        [13, 14],
        [14, 15],
        [15, 16],
        [0, 17],
        [17, 18],
        [18, 19],
        [19, 20],
        [5, 9],
        [9, 13],
        [13, 17],
        [0, 5],
      ];

      ctx.shadowBlur = 15;
      ctx.shadowColor = color;
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;

      ctx.beginPath();
      CONNECTIONS.forEach(([a, b]) => {
        ctx.moveTo(pts[a].x * ctx.canvas.width, pts[a].y * ctx.canvas.height);
        ctx.lineTo(pts[b].x * ctx.canvas.width, pts[b].y * ctx.canvas.height);
      });
      ctx.stroke();

      pts.forEach((pt: any, i: number) => {
        const x = pt.x * ctx.canvas.width;
        const y = pt.y * ctx.canvas.height;

        if ([4, 8, 12, 16, 20].includes(i)) {
          ctx.strokeStyle = color;
          ctx.lineWidth = 2;
          ctx.strokeRect(x - 6, y - 6, 12, 12);
        } else {
          ctx.fillStyle = "#fff";
          ctx.fillRect(x - 2, y - 2, 4, 4);
        }
      });

      ctx.shadowBlur = 0;

      return pts;
    },
    [],
  );

  // Process hand results
  const onResults = useCallback(
    (results: Results) => {
      const canvas = canvasRef.current;
      if (!canvas) return;

      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const state = gestureState.current;
      const now = performance.now();
      const deltaTime = now - state.lastTime;
      state.lastTime = now;

      // Get current state from store
      const { rotation, position, gridSize } = store.getState();

      if (
        !results.multiHandLandmarks ||
        results.multiHandLandmarks.length === 0
      ) {
        setHands([]);
        setMode("navigate");
        setGestureProgress(0, "");
        state.grabTimer =
          state.buildTimer =
          state.eraseTimer =
          state.resetTimer =
          state.rotateTimer =
            0;
        state.isBuilding = state.isGrabbing = state.isErasing = false;
        return;
      }

      let leftHand: any[] | null = null;
      let rightHand: any[] | null = null;
      const handData: HandData[] = [];

      results.multiHandedness?.forEach((hand, idx) => {
        const landmarks = results.multiHandLandmarks[idx];
        const smoothed = drawHand(ctx, landmarks, hand.label);

        handData.push({
          landmarks: smoothed,
          label: hand.label as "Left" | "Right",
        });

        if (hand.label === "Left") leftHand = smoothed;
        if (hand.label === "Right") rightHand = smoothed;
      });

      setHands(handData);

      // Two-hand gestures
      if (leftHand && rightHand) {
        const lFist = isFist(leftHand);
        const rFist = isFist(rightHand);
        const lPalm = isPalm(leftHand);
        const rPalm = isPalm(rightHand);

        // TWO FISTS = RESET
        if (lFist && rFist) {
          state.rotateTimer = 0;
          state.resetTimer += deltaTime;
          const progress = Math.min(state.resetTimer / CONFIG.RESET_HOLD, 1);
          setGestureProgress(progress, "reset");

          if (state.resetTimer >= CONFIG.RESET_HOLD) {
            resetAll();
            setMode("navigate");
          } else {
            setMode("navigate");
          }
          return;
        } else {
          state.resetTimer = 0;
        }

        // TWO PALMS = ROTATE
        if (lPalm && rPalm) {
          state.rotateTimer += deltaTime;
          const progress = Math.min(state.rotateTimer / CONFIG.ROTATE_HOLD, 1);
          setGestureProgress(progress, "rotate");

          if (state.rotateTimer >= CONFIG.ROTATE_HOLD) {
            const rh = rightHand as any[];
            const lh = leftHand as any[];
            const dx = rh[9].x - lh[9].x - 0.5;
            const dy = rh[9].y - lh[9].y;
            setRotation([
              rotation[0] + dy * 0.05,
              rotation[1] + dx * 0.05,
              rotation[2],
            ]);
            setMode("rotating");
          }
          return;
        } else {
          state.rotateTimer = 0;
        }
      } else {
        state.resetTimer = state.rotateTimer = 0;
      }

      // Left hand: GRAB
      let leftPinching = false;
      if (leftHand) {
        const lFist = isFist(leftHand);
        leftPinching = isPinching(leftHand);
        const handWorldPos = landmarkToWorld(leftHand[9]);

        if (lFist) {
          state.grabTimer += deltaTime;
          const progress = Math.min(state.grabTimer / CONFIG.GRAB_HOLD, 1);
          setGestureProgress(progress, "grab");

          if (state.grabTimer >= CONFIG.GRAB_HOLD) {
            if (!state.isGrabbing) {
              state.grabOffset = [
                position[0] - handWorldPos[0],
                position[1] - handWorldPos[1],
                position[2] - handWorldPos[2],
              ];
              state.isGrabbing = true;
            }
            setPosition([
              handWorldPos[0] + state.grabOffset[0],
              handWorldPos[1] + state.grabOffset[1],
              handWorldPos[2] + state.grabOffset[2],
            ]);
            setMode("grabbing");
          }
        } else {
          state.isGrabbing = false;
          state.grabTimer = 0;
        }
      }

      // Right hand: BUILD/ERASE
      if (rightHand && !state.isGrabbing) {
        const indexTip = rightHand[8];
        const rPinching = isPinching(rightHand);
        const rPointing = isPointing(rightHand);
        const rPalm = isPalm(rightHand);

        const worldPos = landmarkToWorld(indexTip);
        const gx = snapToGrid(worldPos[0] - position[0], gridSize);
        const gy = snapToGrid(worldPos[1] - position[1], gridSize);
        const gz = snapToGrid(worldPos[2] - position[2], gridSize);

        // LEFT PINCH + RIGHT POINT = ERASE
        if (leftPinching && rPointing && !rPalm) {
          state.buildTimer = 0;
          state.eraseTimer += deltaTime;
          const progress = Math.min(state.eraseTimer / CONFIG.ERASE_HOLD, 1);
          setGestureProgress(progress, "erase");

          if (state.eraseTimer >= CONFIG.ERASE_HOLD) {
            state.isErasing = true;
            const key = `${gx.toFixed(1)},${gy.toFixed(1)},${gz.toFixed(1)}`;
            removeVoxel(key);
            setMode("erasing");
          }
        }
        // RIGHT PINCH = BUILD
        else if (rPinching && !rPalm) {
          state.eraseTimer = 0;
          state.isErasing = false;
          state.buildTimer += deltaTime;
          const progress = Math.min(state.buildTimer / CONFIG.BUILD_HOLD, 1);
          setGestureProgress(progress, "build");

          if (state.buildTimer >= CONFIG.BUILD_HOLD) {
            if (!state.isBuilding) {
              state.startPinchPos = [gx, gy, gz];
              clearSketch();
              state.isBuilding = true;
              state.activeAxis = null;
            } else {
              const dx = Math.abs(gx - state.startPinchPos![0]);
              const dy = Math.abs(gy - state.startPinchPos![1]);
              const dz = Math.abs(gz - state.startPinchPos![2]);

              if (!state.activeAxis && (dx > 0.5 || dy > 0.5 || dz > 0.5)) {
                if (dx >= dy && dx >= dz) state.activeAxis = "x";
                else if (dy >= dx && dy >= dz) state.activeAxis = "y";
                else state.activeAxis = "z";
              }

              let tx = state.startPinchPos![0];
              let ty = state.startPinchPos![1];
              let tz = state.startPinchPos![2];

              if (state.activeAxis === "x") tx = gx;
              else if (state.activeAxis === "y") ty = gy;
              else if (state.activeAxis === "z") tz = gz;

              addSketchVoxel([tx, ty, tz]);
            }
            setMode("building");
          }
        }
        // PALM OPEN = COMMIT
        else if (rPalm) {
          if (state.isBuilding) {
            commitSketch();
          }
          state.isBuilding = false;
          state.isErasing = false;
          state.buildTimer = state.eraseTimer = 0;
          state.activeAxis = null;
          setMode("navigate");
          setGestureProgress(0, "");
        } else {
          if (!state.isBuilding && !state.isErasing) {
            setGestureProgress(0, "");
          }
        }
      }
    },
    // Use empty array - we get current values from store.getState()
    [
      setHands,
      setMode,
      setGestureProgress,
      setRotation,
      setPosition,
      addSketchVoxel,
      commitSketch,
      clearSketch,
      removeVoxel,
      resetAll,
      store,
    ],
  );

  // Keep onResultsRef updated
  useEffect(() => {
    onResultsRef.current = onResults;
  }, [onResults]);

  // Initialize MediaPipe - use a module-level singleton to prevent WASM conflicts
  useEffect(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;

    // Prevent multiple initializations (important for React Strict Mode)
    if (handsRef.current) return;

    let isActive = true;
    let camera: Camera | null = null;

    const hands = new Hands({
      locateFile: (file) =>
        `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`,
    });

    hands.setOptions({
      maxNumHands: 2,
      modelComplexity: 1,
      minDetectionConfidence: 0.8,
      minTrackingConfidence: 0.8,
    });

    hands.onResults((results) => {
      if (isActive && onResultsRef.current) {
        onResultsRef.current(results);
      }
    });

    handsRef.current = hands;

    camera = new Camera(video, {
      onFrame: async () => {
        if (!isActive || !handsRef.current) return;
        canvas.width = video.videoWidth || 1280;
        canvas.height = video.videoHeight || 720;
        try {
          await handsRef.current.send({ image: video });
        } catch (e) {
          // Ignore send errors during cleanup
        }
      },
      width: 1280,
      height: 720,
    });

    camera.start();
    cameraRef.current = camera;

    return () => {
      isActive = false;

      if (cameraRef.current) {
        cameraRef.current.stop();
        cameraRef.current = null;
      }

      // Don't close hands immediately - let it be reused or garbage collected
      // Closing causes WASM module conflicts on hot reload
      handsRef.current = null;
    };
  }, []); // Empty dependency - only initialize once

  return { gestureState };
}
