import React, { Suspense, useRef, useMemo, useEffect, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Float, ContactShadows } from "@react-three/drei";
import * as THREE from "three";

/**
 * 3D Avatar — procedurally built head with idle motion, blink, lipsync,
 * gentle gaze toward mouse, breathing. No external GLB required.
 *
 * Props:
 *  - variant: 'aria' | 'kai' | 'maya' | 'iris'
 *  - speaking: boolean  (drives mouth amplitude)
 *  - listening: boolean
 *  - amplitude: 0..1    (optional, override animated mouth opening)
 *  - height: css size
 */

export const AVATAR_VARIANTS = {
  aria:  { skin: "#f3c9a8", hair: "#3b2a1d", lips: "#c97862", eye: "#386b5e", outfit: "#0d5050", name: "Aria",  role: "Admissions Liaison", lang: "EN \u2022 ES \u2022 HI \u2022 ZH" },
  kai:   { skin: "#e0b48c", hair: "#1d2438", lips: "#a85a4a", eye: "#2a4a7a", outfit: "#1f3a5f", name: "Kai",   role: "Helpdesk Specialist", lang: "EN \u2022 FR \u2022 AR \u2022 DE" },
  maya:  { skin: "#d29d75", hair: "#2a1a14", lips: "#b35d4a", eye: "#5a3a1f", outfit: "#7a3a16", name: "Maya",  role: "Financial Aid Advisor", lang: "EN \u2022 PT \u2022 SW \u2022 BN" },
  iris:  { skin: "#f5d3b0", hair: "#5a3924", lips: "#c66a52", eye: "#3a5a3a", outfit: "#3a5a3a", name: "Iris",  role: "Alumni & Outreach", lang: "EN \u2022 JA \u2022 KO \u2022 IT" }
};

function HeadModel({ palette, speaking, listening, amplitude }) {
  const group = useRef();
  const head = useRef();
  const lEye = useRef();
  const rEye = useRef();
  const lLid = useRef();
  const rLid = useRef();
  const mouth = useRef();
  const lBrow = useRef();
  const rBrow = useRef();
  const torso = useRef();

  const { mouse } = useThree();
  const blinkRef = useRef({ next: 2.5, t: 0, dur: 0.14 });
  const lipPhase = useRef(0);
  const ampRef = useRef(0);

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime;

    // ====== Idle breathing ======
    if (group.current) {
      group.current.position.y = Math.sin(t * 1.2) * 0.04;
    }

    // ====== Head look-at-mouse ======
    if (head.current) {
      const targetY = THREE.MathUtils.clamp(mouse.x * 0.55, -0.6, 0.6);
      const targetX = THREE.MathUtils.clamp(-mouse.y * 0.35, -0.4, 0.4);
      head.current.rotation.y += (targetY - head.current.rotation.y) * 0.08;
      head.current.rotation.x += (targetX - head.current.rotation.x) * 0.08;
      head.current.rotation.z = Math.sin(t * 0.5) * 0.02;
    }
    if (torso.current) {
      torso.current.rotation.y = Math.sin(t * 0.6) * 0.05;
    }

    // ====== Eyes follow mouse (subtle) ======
    [lEye, rEye].forEach((ref) => {
      if (ref.current) {
        ref.current.position.x = (ref === lEye ? -0.18 : 0.18) + mouse.x * 0.025;
        ref.current.position.y = 0.06 + mouse.y * 0.015;
      }
    });

    // ====== Blink ======
    const b = blinkRef.current;
    b.next -= delta;
    if (b.next <= 0) { b.t = b.dur; b.next = 2.5 + Math.random() * 3.5; }
    // closed ratio: 1 = fully closed
    let closed = 0;
    if (b.t > 0) {
      const p = 1 - (b.t / b.dur);
      closed = Math.sin(p * Math.PI); // 0 -> 1 -> 0
      b.t -= delta;
    }
    [lLid, rLid].forEach((ref) => {
      if (ref.current) {
        ref.current.scale.y = 0.05 + closed * 1.6;
        ref.current.material.opacity = closed > 0.05 ? 1 : 0;
      }
    });

    // ====== Mouth (lip sync via mocked amplitude) ======
    const target = amplitude != null
      ? amplitude
      : speaking
        ? (0.55 + 0.45 * Math.sin(t * 11)) * (0.5 + 0.5 * Math.sin(t * 4.3 + 1.3))
        : listening
          ? 0.06 + 0.03 * Math.sin(t * 2)
          : 0.02;
    ampRef.current += (target - ampRef.current) * 0.25;
    if (mouth.current) {
      const amp = Math.max(0, ampRef.current);
      mouth.current.scale.y = 0.55 + amp * 1.4;
      mouth.current.scale.x = 1 + amp * 0.18;
      mouth.current.position.y = -0.36 - amp * 0.025;
    }

    // ====== Brows micro-expression ======
    const browLift = speaking ? Math.sin(t * 6) * 0.02 : Math.sin(t * 1.4) * 0.01;
    if (lBrow.current) lBrow.current.position.y = 0.28 + browLift;
    if (rBrow.current) rBrow.current.position.y = 0.28 + browLift;
    lipPhase.current += delta;
  });

  // Skin material — soft, slight subsurface look via emissive tone
  const skinMat = useMemo(() => new THREE.MeshStandardMaterial({
    color: palette.skin,
    roughness: 0.6,
    metalness: 0.02,
    emissive: new THREE.Color(palette.skin).multiplyScalar(0.08),
  }), [palette.skin]);

  const hairMat = useMemo(() => new THREE.MeshStandardMaterial({
    color: palette.hair, roughness: 0.45, metalness: 0.15
  }), [palette.hair]);

  return (
    <group ref={group} position={[0, -0.25, 0]} scale={0.78}>
      {/* shoulders / torso */}
      <group ref={torso} position={[0, -1.55, 0]}>
        <mesh castShadow position={[0, 0.05, 0]}>
          <cylinderGeometry args={[0.95, 1.15, 0.55, 32]} />
          <meshStandardMaterial color={palette.outfit} roughness={0.7} />
        </mesh>
        {/* collar */}
        <mesh position={[0, 0.32, 0.02]}>
          <torusGeometry args={[0.48, 0.05, 12, 32]} />
          <meshStandardMaterial color={palette.outfit} roughness={0.5} metalness={0.2} />
        </mesh>
        {/* neck */}
        <mesh position={[0, 0.55, 0]}>
          <cylinderGeometry args={[0.22, 0.26, 0.4, 24]} />
          <primitive object={skinMat} attach="material" />
        </mesh>
      </group>

      {/* head */}
      <group ref={head} position={[0, 0, 0]}>
        {/* skull */}
        <mesh castShadow>
          <sphereGeometry args={[0.92, 64, 64]} />
          <primitive object={skinMat} attach="material" />
        </mesh>
        {/* slight chin extension */}
        <mesh position={[0, -0.42, 0.18]}>
          <sphereGeometry args={[0.45, 32, 32]} />
          <primitive object={skinMat} attach="material" />
        </mesh>

        {/* hair top dome */}
        <mesh position={[0, 0.32, -0.05]} rotation={[-0.05, 0, 0]}>
          <sphereGeometry args={[0.99, 48, 48, 0, Math.PI * 2, 0, Math.PI * 0.65]} />
          <primitive object={hairMat} attach="material" />
        </mesh>
        {/* hair fringe */}
        <mesh position={[0, 0.62, 0.05]}>
          <sphereGeometry args={[0.55, 24, 24]} />
          <primitive object={hairMat} attach="material" />
        </mesh>
        {/* hair side tufts */}
        <mesh position={[-0.75, -0.1, 0.0]} rotation={[0, 0, -0.4]}>
          <sphereGeometry args={[0.35, 24, 24]} />
          <primitive object={hairMat} attach="material" />
        </mesh>
        <mesh position={[0.75, -0.1, 0.0]} rotation={[0, 0, 0.4]}>
          <sphereGeometry args={[0.35, 24, 24]} />
          <primitive object={hairMat} attach="material" />
        </mesh>

        {/* ears */}
        <mesh position={[-0.9, -0.05, 0]} rotation={[0, -Math.PI / 2, 0]}>
          <sphereGeometry args={[0.13, 18, 18]} />
          <primitive object={skinMat} attach="material" />
        </mesh>
        <mesh position={[0.9, -0.05, 0]} rotation={[0, Math.PI / 2, 0]}>
          <sphereGeometry args={[0.13, 18, 18]} />
          <primitive object={skinMat} attach="material" />
        </mesh>

        {/* brows */}
        <mesh ref={lBrow} position={[-0.26, 0.28, 0.78]} rotation={[0.1, 0, 0.12]}>
          <boxGeometry args={[0.22, 0.045, 0.05]} />
          <meshStandardMaterial color={palette.hair} roughness={0.6} />
        </mesh>
        <mesh ref={rBrow} position={[0.26, 0.28, 0.78]} rotation={[0.1, 0, -0.12]}>
          <boxGeometry args={[0.22, 0.045, 0.05]} />
          <meshStandardMaterial color={palette.hair} roughness={0.6} />
        </mesh>

        {/* eye whites + iris. Lid is a thin flat plane in front; when blinking, scale.y \u2192 1 to close. */}
        <group position={[0, 0.08, 0.82]}>
          {/* left eye */}
          <mesh ref={lEye} position={[-0.18, 0.06, 0]}>
            <sphereGeometry args={[0.105, 24, 24]} />
            <meshStandardMaterial color="#fbfaf6" roughness={0.25} />
          </mesh>
          <mesh position={[-0.18, 0.06, 0.075]}>
            <sphereGeometry args={[0.05, 18, 18]} />
            <meshStandardMaterial color={palette.eye} roughness={0.3} emissive={palette.eye} emissiveIntensity={0.18} />
          </mesh>
          <mesh position={[-0.18, 0.065, 0.118]}>
            <sphereGeometry args={[0.018, 12, 12]} />
            <meshBasicMaterial color="#0c0c0c" />
          </mesh>
          {/* highlight */}
          <mesh position={[-0.165, 0.085, 0.125]}>
            <sphereGeometry args={[0.008, 10, 10]} />
            <meshBasicMaterial color="#ffffff" />
          </mesh>
          {/* upper lid (flat, scales Y to close) */}
          <mesh ref={lLid} position={[-0.18, 0.06, 0.13]}>
            <planeGeometry args={[0.22, 0.14]} />
            <meshStandardMaterial color={palette.skin} roughness={0.6} side={2} transparent opacity={0.0} />
          </mesh>

          {/* right eye */}
          <mesh ref={rEye} position={[0.18, 0.06, 0]}>
            <sphereGeometry args={[0.105, 24, 24]} />
            <meshStandardMaterial color="#fbfaf6" roughness={0.25} />
          </mesh>
          <mesh position={[0.18, 0.06, 0.075]}>
            <sphereGeometry args={[0.05, 18, 18]} />
            <meshStandardMaterial color={palette.eye} roughness={0.3} emissive={palette.eye} emissiveIntensity={0.18} />
          </mesh>
          <mesh position={[0.18, 0.065, 0.118]}>
            <sphereGeometry args={[0.018, 12, 12]} />
            <meshBasicMaterial color="#0c0c0c" />
          </mesh>
          <mesh position={[0.195, 0.085, 0.125]}>
            <sphereGeometry args={[0.008, 10, 10]} />
            <meshBasicMaterial color="#ffffff" />
          </mesh>
          <mesh ref={rLid} position={[0.18, 0.06, 0.13]}>
            <planeGeometry args={[0.22, 0.14]} />
            <meshStandardMaterial color={palette.skin} roughness={0.6} side={2} transparent opacity={0.0} />
          </mesh>
        </group>

        {/* nose - small sphere bridge + tip */}
        <mesh position={[0, -0.08, 0.88]}>
          <sphereGeometry args={[0.075, 18, 18]} />
          <primitive object={skinMat} attach="material" />
        </mesh>

        {/* mouth - subtle, mostly closed lips */}
        <mesh ref={mouth} position={[0, -0.36, 0.86]} scale={[1, 0.6, 1]}>
          <sphereGeometry args={[0.1, 28, 14]} />
          <meshStandardMaterial color={palette.lips} roughness={0.5} />
        </mesh>
        {/* upper lip line */}
        <mesh position={[0, -0.31, 0.88]}>
          <torusGeometry args={[0.11, 0.008, 10, 28, Math.PI]} />
          <meshStandardMaterial color={palette.lips} roughness={0.5} />
        </mesh>

        {/* cheek glow blobs */}
        <mesh position={[-0.45, -0.18, 0.78]}>
          <sphereGeometry args={[0.1, 18, 18]} />
          <meshStandardMaterial color={palette.lips} roughness={0.9} transparent opacity={0.18} />
        </mesh>
        <mesh position={[0.45, -0.18, 0.78]}>
          <sphereGeometry args={[0.1, 18, 18]} />
          <meshStandardMaterial color={palette.lips} roughness={0.9} transparent opacity={0.18} />
        </mesh>
      </group>
    </group>
  );
}

function HaloRing({ active, color = "#e27530" }) {
  const ref = useRef();
  useFrame((s) => {
    if (!ref.current) return;
    ref.current.rotation.z = s.clock.elapsedTime * (active ? 0.8 : 0.25);
    const sc = 1 + (active ? 0.05 * Math.sin(s.clock.elapsedTime * 6) : 0);
    ref.current.scale.set(sc, sc, sc);
  });
  return (
    <mesh ref={ref} position={[0, -0.1, -0.4]} rotation={[Math.PI / 2.4, 0, 0]}>
      <torusGeometry args={[1.6, 0.012, 16, 96]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={active ? 0.9 : 0.3} />
    </mesh>
  );
}

function FloatingChalk() {
  // a few floating chalky particles for vibe
  const refs = useRef([]);
  refs.current = [];
  const positions = useMemo(() => Array.from({ length: 14 }).map(() => ({
    x: (Math.random() - 0.5) * 4,
    y: (Math.random() - 0.5) * 3 + 0.5,
    z: (Math.random() - 0.5) * 1.5 - 0.5,
    s: 0.012 + Math.random() * 0.025,
    p: Math.random() * 10
  })), []);
  useFrame((state) => {
    const t = state.clock.elapsedTime;
    refs.current.forEach((m, i) => {
      if (!m) return;
      const p = positions[i];
      m.position.y = p.y + Math.sin(t * 0.6 + p.p) * 0.15;
      m.position.x = p.x + Math.cos(t * 0.4 + p.p) * 0.08;
    });
  });
  return (
    <group>
      {positions.map((p, i) => (
        <mesh key={i} ref={(el) => (refs.current[i] = el)} position={[p.x, p.y, p.z]}>
          <sphereGeometry args={[p.s, 8, 8]} />
          <meshStandardMaterial color={i % 3 === 0 ? "#e27530" : i % 3 === 1 ? "#107A78" : "#cfa97d"} emissive={i % 3 === 0 ? "#e27530" : "#107A78"} emissiveIntensity={0.4} />
        </mesh>
      ))}
    </group>
  );
}

export default function Avatar3D({
  variant = "aria",
  speaking = false,
  listening = false,
  amplitude,
  height = 460,
  showHalo = true,
  showParticles = true,
  compact = false
}) {
  const palette = AVATAR_VARIANTS[variant] || AVATAR_VARIANTS.aria;
  return (
    <div className="relative w-full" style={{ height }}>
      <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0.05, 6.4], fov: 22 }} shadows gl={{ alpha: true, antialias: true }} style={{ background: "transparent" }}>
        <fog attach="fog" args={["#f6efe2", 7, 12]} />
        <ambientLight intensity={0.55} />
        <directionalLight position={[3, 4, 3]} intensity={1.1} castShadow color="#fff5e3" />
        <directionalLight position={[-3, 1, 2]} intensity={0.5} color="#9fd9d6" />
        <pointLight position={[0, -1, 3]} intensity={0.6} color="#f3b481" />
        <Suspense fallback={null}>
          <Float speed={1.1} rotationIntensity={0.15} floatIntensity={0.5}>
            <HeadModel palette={palette} speaking={speaking} listening={listening} amplitude={amplitude} />
          </Float>
          {showHalo && <HaloRing active={speaking} color={speaking ? "#e27530" : "#107A78"} />}
          {showParticles && <FloatingChalk />}
        </Suspense>
        <ContactShadows position={[0, -1.85, 0]} opacity={0.35} scale={6} blur={2.6} far={4} frames={1} />
        {/* Replace heavy Environment with no preset — saves bandwidth & avoids CDN dependency */}
      </Canvas>
      {/* Soft vignette overlay to blend with page */}
      <div className="pointer-events-none absolute inset-0 rounded-[inherit]" style={{
        background: "radial-gradient(ellipse at 50% 110%, hsl(36 50% 90% / 0.0), hsl(36 50% 92% / 0.5) 80%)"
      }} />
    </div>
  );
}

/** Hook: tiny mock amplitude generator that returns 0..1 changing values when speaking is true. */
export function useMockAmplitude(speaking) {
  const [amp, setAmp] = useState(0);
  useEffect(() => {
    if (!speaking) { setAmp(0); return; }
    let raf;
    const start = performance.now();
    const tick = () => {
      const t = (performance.now() - start) / 1000;
      const a = Math.max(0, 0.55 + 0.45 * Math.sin(t * 9.5)) * (0.4 + 0.6 * Math.abs(Math.sin(t * 3.2 + 0.7)));
      setAmp(a);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [speaking]);
  return amp;
}
