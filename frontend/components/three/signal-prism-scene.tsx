"use client";

import { useMemo, useRef } from "react";
import * as THREE from "three";
import { Canvas, useFrame } from "@react-three/fiber";
import { Line, OrbitControls } from "@react-three/drei";

import type { PrismStage } from "./signal-prism.types";
import styles from "./signal-prism.module.css";

type SignalPrismSceneProps = {
  activeStage: PrismStage;
  onStageSelect: (stage: PrismStage) => void;
  reducedMotion: boolean;
};

type StageNodeConfig = {
  id: PrismStage;
  position: [number, number, number];
  color: string;
};

const stageNodes: StageNodeConfig[] = [
  { id: "intent", position: [-1.28, 0.65, 0.12], color: "#C9F36B" },
  { id: "entities", position: [1.28, 0.65, 0.12], color: "#E7ECDD" },
  { id: "priority", position: [0, -1.08, 0.18], color: "#D66E52" },
];

function InteractiveNode({
  node,
  active,
  onSelect,
}: {
  node: StageNodeConfig;
  active: boolean;
  onSelect: (stage: PrismStage) => void;
}) {
  return (
    <group position={node.position}>
      <mesh
        onClick={(event) => {
          event.stopPropagation();
          onSelect(node.id);
        }}
        onPointerOver={(event) => {
          event.stopPropagation();
          document.body.style.cursor = "pointer";
        }}
        onPointerOut={() => {
          document.body.style.cursor = "";
        }}
      >
        <sphereGeometry args={[active ? 0.12 : 0.085, 20, 20]} />
        <meshStandardMaterial
          color={active ? node.color : "#AAB5A3"}
          emissive={active ? node.color : "#354238"}
          emissiveIntensity={active ? 0.52 : 0.12}
          roughness={0.3}
          metalness={0.12}
        />
      </mesh>

      <mesh rotation={[Math.PI / 2.4, 0, 0]}>
        <torusGeometry args={[active ? 0.19 : 0.15, 0.007, 8, 40]} />
        <meshBasicMaterial
          color={node.color}
          transparent
          opacity={active ? 0.88 : 0.35}
        />
      </mesh>
    </group>
  );
}

function PrismGeometry({
  activeStage,
  onStageSelect,
  reducedMotion,
}: SignalPrismSceneProps) {
  const rigRef = useRef<THREE.Group>(null);

  const connectorPoints = useMemo(
    () => [
      [0, 0.18, 0.05] as [number, number, number],
      stageNodes[0].position,
      [0, 0.18, 0.05] as [number, number, number],
      stageNodes[1].position,
      [0, -0.3, 0.05] as [number, number, number],
      stageNodes[2].position,
    ],
    [],
  );

  useFrame((state, delta) => {
    if (!rigRef.current || reducedMotion) return;

    const elapsed = state.clock.elapsedTime;
    rigRef.current.rotation.y += delta * 0.075;
    rigRef.current.rotation.x = Math.sin(elapsed * 0.32) * 0.035;
    rigRef.current.position.y = Math.sin(elapsed * 0.52) * 0.035;
  });

  const coreColor =
    activeStage === "priority"
      ? "#D7A18C"
      : activeStage === "entities"
        ? "#E4EBD7"
        : "#C9F36B";

  return (
    <group ref={rigRef}>
      {/* A restrained triangular frustum forms the central signal prism. */}
      <mesh rotation={[0.08, 0.18, -0.12]}>
        <cylinderGeometry args={[0.48, 0.78, 1.42, 3, 1, false]} />
        <meshPhysicalMaterial
          color={coreColor}
          roughness={0.24}
          metalness={0.04}
          transparent
          opacity={0.82}
          transmission={0.12}
          thickness={0.75}
          clearcoat={0.7}
          clearcoatRoughness={0.2}
        />
      </mesh>

      {/* A fine wireframe reveals the geometry without adding visual noise. */}
      <mesh rotation={[0.08, 0.18, -0.12]}>
        <cylinderGeometry args={[0.48, 0.78, 1.42, 3, 1, false]} />
        <meshBasicMaterial
          color="#60774B"
          wireframe
          transparent
          opacity={0.32}
        />
      </mesh>

      {/* Offset glass planes make the form recognizably layered. */}
      <mesh position={[-0.38, 0.04, 0.32]} rotation={[0.08, -0.42, 0.38]}>
        <boxGeometry args={[0.045, 1.22, 0.025]} />
        <meshPhysicalMaterial
          color="#EEF3DE"
          roughness={0.2}
          metalness={0.02}
          transparent
          opacity={0.78}
          transmission={0.18}
        />
      </mesh>

      <mesh position={[0.43, -0.02, -0.12]} rotation={[0.05, 0.55, -0.24]}>
        <boxGeometry args={[0.055, 1.14, 0.025]} />
        <meshPhysicalMaterial
          color="#9DBA70"
          roughness={0.28}
          transparent
          opacity={0.7}
          transmission={0.12}
        />
      </mesh>

      <mesh position={[0, 0.04, 0.52]} scale={[0.58, 1.08, 0.52]}>
        <octahedronGeometry args={[0.4, 0]} />
        <meshStandardMaterial
          color="#F3F5E9"
          roughness={0.22}
          metalness={0.06}
          transparent
          opacity={0.58}
        />
      </mesh>

      {/* Connector lines link the visual stages to the central object. */}
      <Line
        points={[connectorPoints[0], connectorPoints[1]]}
        color={activeStage === "intent" ? "#C9F36B" : "#778771"}
        lineWidth={activeStage === "intent" ? 1.5 : 0.8}
        transparent
        opacity={0.7}
      />
      <Line
        points={[connectorPoints[2], connectorPoints[3]]}
        color={activeStage === "entities" ? "#E7ECDD" : "#778771"}
        lineWidth={activeStage === "entities" ? 1.5 : 0.8}
        transparent
        opacity={0.7}
      />
      <Line
        points={[connectorPoints[4], connectorPoints[5]]}
        color={activeStage === "priority" ? "#D66E52" : "#778771"}
        lineWidth={activeStage === "priority" ? 1.5 : 0.8}
        transparent
        opacity={0.7}
      />

      {/* A quiet orbital ring gives the scene depth and orientation. */}
      <mesh rotation={[0.86, 0.05, 0.22]}>
        <torusGeometry args={[1.03, 0.006, 8, 88]} />
        <meshBasicMaterial color="#849777" transparent opacity={0.48} />
      </mesh>

      {stageNodes.map((node) => (
        <InteractiveNode
          key={node.id}
          node={node}
          active={activeStage === node.id}
          onSelect={onStageSelect}
        />
      ))}

      <mesh position={[-1.72, -0.62, -0.3]}>
        <sphereGeometry args={[0.025, 10, 10]} />
        <meshBasicMaterial color="#C9F36B" />
      </mesh>
      <mesh position={[1.68, -0.58, -0.28]}>
        <sphereGeometry args={[0.018, 10, 10]} />
        <meshBasicMaterial color="#E7ECDD" />
      </mesh>
    </group>
  );
}

export default function SignalPrismScene(props: SignalPrismSceneProps) {
  return (
    <Canvas
      camera={{ position: [0, 0, 5.2], fov: 38 }}
      dpr={[1, 1.35]}
      frameloop={props.reducedMotion ? "demand" : "always"}
      gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
      fallback={
        <div className={styles.sceneFallback}>
          3D visualization is unavailable in this browser. Use the stage controls below.
        </div>
      }
      onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}
    >
      <ambientLight intensity={1.15} />
      <directionalLight position={[2.5, 3.5, 4]} intensity={1.8} color="#FFFDF4" />
      <pointLight position={[-2, -1, 2]} intensity={7} color="#C9F36B" />
      <pointLight position={[2, 1, -1]} intensity={3} color="#E7ECDD" />

      <PrismGeometry {...props} />

      <OrbitControls
  enablePan={false}
  enableZoom={false}
  enableRotate={true}
  enableDamping={!props.reducedMotion}
  dampingFactor={0.08}
  rotateSpeed={0.42}
  minPolarAngle={Math.PI / 2 - 0.28}
  maxPolarAngle={Math.PI / 2 + 0.28}
/>
    </Canvas>
  );
}
