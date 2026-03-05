import { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Grid, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import { useVoxelStore } from "../store/voxelStore";

// Single Voxel component
function Voxel({
  position,
  color,
  isSketch = false,
}: {
  position: [number, number, number];
  color: string;
  isSketch?: boolean;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  const gridSize = useVoxelStore((state) => state.gridSize);

  return (
    <group position={position}>
      {isSketch ? (
        // Wireframe for sketch voxels
        <mesh ref={meshRef}>
          <boxGeometry
            args={[gridSize * 0.95, gridSize * 0.95, gridSize * 0.95]}
          />
          <meshBasicMaterial
            color={color}
            wireframe
            transparent
            opacity={0.7}
          />
        </mesh>
      ) : (
        // Solid voxel with edges
        <>
          <mesh ref={meshRef}>
            <boxGeometry
              args={[gridSize * 0.92, gridSize * 0.92, gridSize * 0.92]}
            />
            <meshPhongMaterial
              color="#111122"
              emissive={color}
              emissiveIntensity={0.5}
              transparent
              opacity={0.9}
              shininess={100}
            />
          </mesh>
          <lineSegments>
            <edgesGeometry
              args={[
                new THREE.BoxGeometry(
                  gridSize * 0.92,
                  gridSize * 0.92,
                  gridSize * 0.92,
                ),
              ]}
            />
            <lineBasicMaterial color={color} />
          </lineSegments>
        </>
      )}
    </group>
  );
}

// Crosshair cursor
function Crosshair() {
  const gridSize = useVoxelStore((state) => state.gridSize);
  const mode = useVoxelStore((state) => state.mode);
  const hands = useVoxelStore((state) => state.hands);
  const position = useVoxelStore((state) => state.position);

  if (hands.length === 0 || mode === "navigate") return null;

  // Get right hand index tip position
  const rightHand = hands.find((h) => h.label === "Right");
  if (!rightHand) return null;

  const indexTip = rightHand.landmarks[8];
  const worldPos: [number, number, number] = [
    (0.5 - indexTip.x) * 25 - position[0],
    (0.5 - indexTip.y) * 18 - position[1],
    -(indexTip.z || 0) * 25 - position[2],
  ];

  const snappedPos: [number, number, number] = [
    Math.round(worldPos[0] / gridSize) * gridSize,
    Math.round(worldPos[1] / gridSize) * gridSize,
    Math.round(worldPos[2] / gridSize) * gridSize,
  ];

  const color = mode === "erasing" ? "#ff3366" : "#00f0ff";

  return (
    <mesh position={snappedPos}>
      <boxGeometry args={[gridSize, gridSize, gridSize]} />
      <meshBasicMaterial color={color} wireframe transparent opacity={0.6} />
    </mesh>
  );
}

// Scene contents (inside Canvas)
function Scene() {
  const voxels = useVoxelStore((state) => state.voxels);
  const sketchVoxels = useVoxelStore((state) => state.sketchVoxels);
  const rotation = useVoxelStore((state) => state.rotation);
  const position = useVoxelStore((state) => state.position);
  const showGrid = useVoxelStore((state) => state.showGrid);
  const setFps = useVoxelStore((state) => state.setFps);

  const groupRef = useRef<THREE.Group>(null);
  const frameCount = useRef(0);
  const lastTime = useRef(performance.now());

  // FPS counter
  useFrame(() => {
    frameCount.current++;
    const now = performance.now();
    if (now - lastTime.current >= 1000) {
      setFps(frameCount.current);
      frameCount.current = 0;
      lastTime.current = now;
    }
  });

  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <directionalLight position={[5, 10, 5]} intensity={0.8} color="#00f0ff" />
      <directionalLight
        position={[-5, -5, -5]}
        intensity={0.3}
        color="#ff6600"
      />

      {/* Voxel Group */}
      <group ref={groupRef} position={position} rotation={rotation}>
        {/* Grid */}
        {showGrid && (
          <Grid
            position={[0, -5, 0]}
            args={[20, 20]}
            cellSize={1.2}
            cellThickness={0.5}
            cellColor="#111122"
            sectionSize={4.8}
            sectionThickness={1}
            sectionColor="#00f0ff"
            fadeDistance={50}
            fadeStrength={1}
            followCamera={false}
          />
        )}

        {/* Placed Voxels */}
        {Array.from(voxels.values()).map((voxel) => (
          <Voxel key={voxel.id} position={voxel.position} color={voxel.color} />
        ))}

        {/* Sketch Voxels (preview) */}
        {Array.from(sketchVoxels.values()).map((voxel) => (
          <Voxel
            key={`sketch-${voxel.id}`}
            position={voxel.position}
            color={voxel.color}
            isSketch
          />
        ))}

        {/* Crosshair */}
        <Crosshair />
      </group>

      {/* Camera controls (disabled when using hand gestures) */}
      <OrbitControls
        enablePan={false}
        enableZoom={true}
        enableRotate={false}
        minDistance={10}
        maxDistance={50}
      />
    </>
  );
}

// Main VoxelScene component with Canvas wrapper
export function VoxelScene() {
  return (
    <Canvas
      camera={{ position: [0, 8, 25], fov: 60 }}
      gl={{ antialias: true, alpha: true }}
      style={{
        background: "linear-gradient(180deg, #0a0f1e 0%, #1a1f3e 100%)",
      }}
    >
      <Scene />
    </Canvas>
  );
}
