import { create } from "zustand";

export interface Voxel {
  id: string;
  position: [number, number, number];
  color: string;
}

export interface HandData {
  landmarks: { x: number; y: number; z: number }[];
  label: "Left" | "Right";
}

interface VoxelStore {
  // Voxels
  voxels: Map<string, Voxel>;
  sketchVoxels: Map<string, Voxel>;
  selectedColor: string;
  colors: string[];

  // Hand tracking
  hands: HandData[];

  // Camera/View
  rotation: [number, number, number];
  position: [number, number, number];

  // Modes
  mode: "navigate" | "building" | "erasing" | "grabbing" | "rotating";
  gestureProgress: number;
  gestureType: string;

  // Grid
  gridSize: number;
  showGrid: boolean;

  // Stats
  fps: number;

  // Actions
  addVoxel: (position: [number, number, number]) => void;
  removeVoxel: (key: string) => void;
  addSketchVoxel: (position: [number, number, number]) => void;
  commitSketch: () => void;
  clearSketch: () => void;
  resetAll: () => void;
  setColor: (color: string) => void;
  setHands: (hands: HandData[]) => void;
  setRotation: (rotation: [number, number, number]) => void;
  setPosition: (position: [number, number, number]) => void;
  setMode: (mode: VoxelStore["mode"]) => void;
  setGestureProgress: (progress: number, type: string) => void;
  toggleGrid: () => void;
  setFps: (fps: number) => void;
}

const getVoxelKey = (pos: [number, number, number]) =>
  `${pos[0].toFixed(1)},${pos[1].toFixed(1)},${pos[2].toFixed(1)}`;

export const useVoxelStore = create<VoxelStore>((set, get) => ({
  // Initial state
  voxels: new Map(),
  sketchVoxels: new Map(),
  selectedColor: "#00f0ff",
  colors: [
    "#00f0ff",
    "#ff3366",
    "#00ff88",
    "#ffaa00",
    "#aa44ff",
    "#ff6600",
    "#ffffff",
  ],

  hands: [],

  rotation: [0, 0, 0],
  position: [0, 0, 0],

  mode: "navigate",
  gestureProgress: 0,
  gestureType: "",

  gridSize: 1.2,
  showGrid: true,

  fps: 0,

  // Actions
  addVoxel: (position) => {
    const key = getVoxelKey(position);
    const { voxels, selectedColor } = get();
    if (!voxels.has(key)) {
      const newVoxels = new Map(voxels);
      newVoxels.set(key, { id: key, position, color: selectedColor });
      set({ voxels: newVoxels });
    }
  },

  removeVoxel: (key) => {
    const { voxels } = get();
    if (voxels.has(key)) {
      const newVoxels = new Map(voxels);
      newVoxels.delete(key);
      set({ voxels: newVoxels });
    }
  },

  addSketchVoxel: (position) => {
    const key = getVoxelKey(position);
    const { sketchVoxels, voxels, selectedColor } = get();
    if (!sketchVoxels.has(key) && !voxels.has(key)) {
      const newSketch = new Map(sketchVoxels);
      newSketch.set(key, { id: key, position, color: selectedColor });
      set({ sketchVoxels: newSketch });
    }
  },

  commitSketch: () => {
    const { sketchVoxels, voxels } = get();
    const newVoxels = new Map(voxels);
    sketchVoxels.forEach((voxel, key) => {
      newVoxels.set(key, voxel);
    });
    set({ voxels: newVoxels, sketchVoxels: new Map() });
  },

  clearSketch: () => set({ sketchVoxels: new Map() }),

  resetAll: () =>
    set({
      voxels: new Map(),
      sketchVoxels: new Map(),
      rotation: [0, 0, 0],
      position: [0, 0, 0],
      mode: "navigate",
      gestureProgress: 0,
    }),

  setColor: (color) => set({ selectedColor: color }),
  setHands: (hands) => set({ hands }),
  setRotation: (rotation) => set({ rotation }),
  setPosition: (position) => set({ position }),
  setMode: (mode) => set({ mode }),
  setGestureProgress: (progress, type) =>
    set({ gestureProgress: progress, gestureType: type }),
  toggleGrid: () => set((state) => ({ showGrid: !state.showGrid })),
  setFps: (fps) => set({ fps }),
}));
