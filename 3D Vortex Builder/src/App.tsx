import { useRef } from "react";
import { VoxelScene } from "./components/VoxelScene";
import { UI } from "./components/UI";
import { useHandTracking } from "./hooks/useHandTracking";
import "./App.css";

function App() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // Initialize hand tracking
  useHandTracking(videoRef, canvasRef);

  return (
    <div className="app-container">
      {/* Video element for webcam (hidden) */}
      <video ref={videoRef} className="video-feed" autoPlay playsInline muted />

      {/* Hand tracking canvas overlay */}
      <canvas ref={canvasRef} className="hand-canvas" />

      {/* Three.js 3D Scene */}
      <div className="scene-container">
        <VoxelScene />
      </div>

      {/* UI Overlay */}
      <UI />
    </div>
  );
}

export default App;
