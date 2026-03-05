import { useVoxelStore } from "../store/voxelStore";
import "./UI.css";

export function UI() {
  const {
    mode,
    voxels,
    gestureProgress,
    gestureType,
    fps,
    hands,
    selectedColor,
    colors,
    setColor,
    showGrid,
    toggleGrid,
    resetAll,
  } = useVoxelStore();

  const getModeDisplay = () => {
    switch (mode) {
      case "building":
        return { text: "BUILDING", class: "active" };
      case "erasing":
        return { text: "ERASING", class: "danger" };
      case "grabbing":
        return { text: "GRABBED", class: "warning" };
      case "rotating":
        return { text: "ROTATING", class: "active" };
      default:
        return { text: "NAVIGATE", class: "" };
    }
  };

  const modeDisplay = getModeDisplay();

  const getProgressColor = () => {
    switch (gestureType) {
      case "build":
        return "#00ff88";
      case "erase":
        return "#ff3366";
      case "grab":
        return "#ff6600";
      case "rotate":
        return "#00f0ff";
      case "reset":
        return "#ff3366";
      default:
        return "#ffffff";
    }
  };

  const getProgressLabel = () => {
    switch (gestureType) {
      case "build":
        return "BUILD LOCK";
      case "erase":
        return "ERASE LOCK";
      case "grab":
        return "GRAB LOCK";
      case "rotate":
        return "ROTATE LOCK";
      case "reset":
        return "RESET LOCK";
      default:
        return "";
    }
  };

  return (
    <>
      {/* Main UI Panel */}
      <div className="ui-panel">
        <div className="ui-title">🧊 3D VOXEL BUILDER</div>

        <div className="ui-row">
          <span className="ui-label">STATUS</span>
          <span
            className={`ui-value ${hands.length > 0 ? "active" : "warning"}`}
          >
            {hands.length > 0 ? "TRACKING" : "NO HANDS"}
          </span>
        </div>

        <div className="ui-row">
          <span className="ui-label">MODE</span>
          <span className={`ui-value ${modeDisplay.class}`}>
            {modeDisplay.text}
          </span>
        </div>

        <div className="ui-row">
          <span className="ui-label">VOXELS</span>
          <span className="ui-value">{voxels.size}</span>
        </div>

        <div className="ui-row">
          <span className="ui-label">HANDS</span>
          <span className="ui-value">{hands.length}</span>
        </div>

        <div className="ui-divider" />

        <div className="ui-label">BLOCK COLOR</div>
        <div className="color-selector">
          {colors.map((color) => (
            <button
              key={color}
              className={`color-btn ${selectedColor === color ? "selected" : ""}`}
              style={{ backgroundColor: color }}
              onClick={() => setColor(color)}
            />
          ))}
        </div>

        <div className="ui-divider" />

        <div className="button-row">
          <button className="ui-btn" onClick={toggleGrid}>
            {showGrid ? "🔲 HIDE GRID" : "🔳 SHOW GRID"}
          </button>
          <button className="ui-btn danger" onClick={resetAll}>
            🗑️ RESET
          </button>
        </div>
      </div>

      {/* FPS Counter */}
      <div className="stats-panel">
        <div className="fps">{fps} FPS</div>
        <div className="stats-label">RENDER</div>
      </div>

      {/* Progress Indicator */}
      {gestureProgress > 0 && (
        <div className="progress-container">
          <svg className="progress-ring" viewBox="0 0 100 100">
            <circle className="progress-ring-bg" cx="50" cy="50" r="40" />
            <circle
              className="progress-ring-fill"
              cx="50"
              cy="50"
              r="40"
              style={{
                strokeDasharray: `${gestureProgress * 251.2} 251.2`,
                stroke: getProgressColor(),
              }}
            />
          </svg>
          <div className="progress-text" style={{ color: getProgressColor() }}>
            {Math.round(gestureProgress * 100)}%
          </div>
          <div className="progress-label">{getProgressLabel()}</div>
        </div>
      )}

      {/* Gesture Guide */}
      <div className="gesture-guide">
        <div className="guide-title">GESTURE CONTROLS</div>

        <div className="gesture-row">
          <span className="gesture-icon">👌</span>
          <span className="gesture-key">R-PINCH (0.5s)</span>
          <span className="gesture-desc">→ Build Mode</span>
        </div>

        <div className="gesture-row">
          <span className="gesture-icon">✋</span>
          <span className="gesture-key">R-PALM</span>
          <span className="gesture-desc">→ Commit Blocks</span>
        </div>

        <div className="gesture-row">
          <span className="gesture-icon">✊</span>
          <span className="gesture-key">L-FIST (0.5s)</span>
          <span className="gesture-desc">→ Grab & Move</span>
        </div>

        <div className="gesture-row">
          <span className="gesture-icon">👌☝️</span>
          <span className="gesture-key">L-PINCH + R-POINT</span>
          <span className="gesture-desc">→ Erase Mode</span>
        </div>

        <div className="gesture-row">
          <span className="gesture-icon">✊✊</span>
          <span className="gesture-key">2 FISTS (1s)</span>
          <span className="gesture-desc">→ Reset All</span>
        </div>

        <div className="gesture-row">
          <span className="gesture-icon">✋✋</span>
          <span className="gesture-key">2 PALMS (1s)</span>
          <span className="gesture-desc">→ Rotate View</span>
        </div>
      </div>
    </>
  );
}
