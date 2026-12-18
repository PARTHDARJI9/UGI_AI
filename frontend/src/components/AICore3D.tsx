import { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { MeshTransmissionMaterial, Sparkles, Float, Environment, Lightformer } from '@react-three/drei';
import { EffectComposer, Bloom } from '@react-three/postprocessing';
import type { AIState } from '../store/uiStore';

const STATE_COLOR: Record<AIState, string> = {
  OFFLINE:   '#334155',
  IDLE:      '#06b6d4', // Cyan
  LISTENING: '#3b82f6', // Electric Blue
  THINKING:  '#8b5cf6', // Violet
  EXECUTING: '#f59e0b', // Amber
  SPEAKING:  '#10b981', // Emerald
  ALERT:     '#ef4444', // Warning Red
  ERROR:     '#ef4444', // Red
};

const STATE_SPEED: Record<AIState, number> = {
  OFFLINE:   0.05,
  IDLE:      0.15,
  LISTENING: 0.45,
  THINKING:  1.30,
  EXECUTING: 0.85,
  SPEAKING:  0.65,
  ALERT:     0.90,
  ERROR:     0.25,
};

// ----- Inner Energy Core -----
function EnergyCore({ aiState, audioLevel }: { aiState: AIState; audioLevel: number }) {
  const ref = useRef<THREE.Mesh>(null!);
  const color = STATE_COLOR[aiState] || '#06b6d4';
  const speed = STATE_SPEED[aiState] ?? 0.15;

  useFrame((state) => {
    if (ref.current) {
      const t = state.clock.elapsedTime;
      const audioPulse = audioLevel * 0.4;
      const basePulse = 1.0 + 0.12 * Math.sin(t * (aiState === 'THINKING' ? 6 : 2.5));
      ref.current.scale.setScalar(basePulse + audioPulse);
      ref.current.rotation.x = t * speed;
      ref.current.rotation.y = t * speed * 1.5;
    }
  });

  return (
    <mesh ref={ref}>
      <icosahedronGeometry args={[1.2, 4]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={aiState === 'ALERT' ? 2.5 : 1.4}
        wireframe={aiState === 'THINKING' || aiState === 'EXECUTING'}
        transparent
        opacity={0.65}
      />
    </mesh>
  );
}

// ----- Orbital Tech Rings -----
function OrbitalRing({ radius, speed, axis, color }: {
  radius: number;
  speed: number;
  axis: 'x' | 'y' | 'z';
  color: string;
}) {
  const ref = useRef<THREE.Mesh>(null!);

  useFrame((state) => {
    if (ref.current) {
      const t = state.clock.elapsedTime;
      if (axis === 'x') ref.current.rotation.x = t * speed;
      if (axis === 'y') ref.current.rotation.y = t * speed;
      if (axis === 'z') ref.current.rotation.z = t * speed;
    }
  });

  return (
    <mesh ref={ref}>
      <torusGeometry args={[radius, 0.015, 16, 64]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.8} transparent opacity={0.4} />
    </mesh>
  );
}

// ----- Outer Glass Hologram Orb -----
function GlassOrb({ aiState, audioLevel }: { aiState: AIState; audioLevel: number }) {
  const ref = useRef<THREE.Mesh>(null!);
  const color = STATE_COLOR[aiState] || '#06b6d4';
  const speed = STATE_SPEED[aiState] ?? 0.15;

  useFrame((state) => {
    if (ref.current) {
      const t = state.clock.elapsedTime;
      ref.current.rotation.y = t * speed * 0.25;
      ref.current.rotation.z = t * speed * 0.15;

      const scale = 1 + (audioLevel * 0.15) + 0.02 * Math.sin(t * 1.5);
      ref.current.scale.setScalar(scale);
    }
  });

  return (
    <mesh ref={ref}>
      <sphereGeometry args={[2.0, 64, 64]} />
      <MeshTransmissionMaterial
        backside
        backsideThickness={2.0}
        thickness={0.85}
        chromaticAberration={0.08}
        anisotropy={0.3}
        distortion={aiState === 'LISTENING' || aiState === 'SPEAKING' ? 0.35 : 0.06}
        distortionScale={0.2}
        temporalDistortion={aiState === 'LISTENING' ? 0.25 : 0.03}
        color={color}
        envMapIntensity={1.8}
        clearcoat={1}
        clearcoatRoughness={0.15}
      />
    </mesh>
  );
}

// ----- Main Scene -----
function Scene({ aiState, audioLevel }: { aiState: AIState; audioLevel: number }) {
  const color = STATE_COLOR[aiState] || '#06b6d4';

  return (
    <>
      <ambientLight intensity={0.6} />
      <pointLight color={color} intensity={10} distance={18} position={[0, 0, 0]} />
      <spotLight color={color} intensity={6} position={[5, 10, 5]} angle={0.6} penumbra={1} />

      <Environment preset="city">
        <Lightformer intensity={4} rotation-x={Math.PI / 2} position={[0, 5, -9]} scale={[10, 10, 1]} />
        <Lightformer intensity={2} rotation-y={Math.PI / 2} position={[-5, 1, -1]} scale={[10, 2, 1]} />
      </Environment>

      <Float speed={2} rotationIntensity={0.4} floatIntensity={0.6}>
        <EnergyCore aiState={aiState} audioLevel={audioLevel} />
        <GlassOrb aiState={aiState} audioLevel={audioLevel} />
        <OrbitalRing radius={2.4} speed={0.4} axis="x" color={color} />
        <OrbitalRing radius={2.8} speed={-0.3} axis="y" color={color} />
      </Float>

      {/* Floating Particle Aura */}
      <Sparkles
        count={280}
        scale={8}
        size={3.5}
        speed={0.6}
        opacity={0.8}
        color={color}
      />

      {/* Cyber Grid Floor */}
      <gridHelper args={[24, 48, color, '#0a1020']} position={[0, -3.8, 0]} />

      <EffectComposer disableNormalPass>
        <Bloom luminanceThreshold={0.55} mipmapBlur luminanceSmoothing={0.5} intensity={0.6} />
      </EffectComposer>
    </>
  );
}

export function AICore3D({ aiState, audioLevel = 0 }: { aiState: AIState; audioLevel?: number }) {
  return (
    <Canvas
      camera={{ position: [0, 0, 8.2], fov: 45 }}
      gl={{ antialias: true, alpha: true }}
      style={{ background: 'transparent' }}
    >
      <Scene aiState={aiState} audioLevel={audioLevel} />
    </Canvas>
  );
}
