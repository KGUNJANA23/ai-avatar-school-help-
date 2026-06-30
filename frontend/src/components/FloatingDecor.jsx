import React, { useEffect, useRef } from "react";
import { BookOpen, Pencil, Feather, Sigma, Compass, Atom } from "lucide-react";
import { useLocation } from "react-router-dom";

// Decorative floating university elements: books, pencil, math sigma, equations, compass.
// Mouse parallax with light spring.
const items = [
  { Icon: BookOpen, x: "6%", y: "18%", size: 36, rot: -12, depth: 26, color: "hsl(var(--primary))" },
  { Icon: Pencil,   x: "88%", y: "22%", size: 30, rot: 28,  depth: 18, color: "hsl(var(--accent))" },
  { Icon: Sigma,    x: "82%", y: "68%", size: 34, rot: -8,  depth: 30, color: "hsl(var(--sage))" },
  { Icon: Feather,  x: "4%",  y: "72%", size: 32, rot: 18,  depth: 22, color: "hsl(var(--primary-glow))" },
  { Icon: Compass,  x: "50%", y: "6%",  size: 26, rot: 0,   depth: 14, color: "hsl(var(--ink) / 0.5)" },
  { Icon: Atom,     x: "45%", y: "94%", size: 28, rot: 12,  depth: 20, color: "hsl(var(--accent))" }
];

const equations = [
  { t: "∫ f(x)dx", x: "12%", y: "45%" },
  { t: "E = mc²",  x: "78%", y: "40%" },
  { t: "∇·E = ρ/ε₀", x: "25%", y: "82%" },
  { t: "π ≈ 3.14159", x: "68%", y: "10%" }
];

export default function FloatingDecor() {
  const ref = useRef(null);
  const loc = useLocation();
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let raf = 0;
    let tx = 0, ty = 0, cx = 0, cy = 0;
    let animating = false;

    const tick = () => {
      const dx = tx - cx;
      const dy = ty - cy;
      cx += dx * 0.06;
      cy += dy * 0.06;
      el.style.setProperty("--mx", String(cx));
      el.style.setProperty("--my", String(cy));

      if (Math.abs(dx) > 0.001 || Math.abs(dy) > 0.001) {
        raf = requestAnimationFrame(tick);
      } else {
        animating = false;
      }
    };

    const onMove = (e) => {
      const w = window.innerWidth, h = window.innerHeight;
      tx = (e.clientX / w - 0.5) * 2;
      ty = (e.clientY / h - 0.5) * 2;
      if (!animating) {
        animating = true;
        raf = requestAnimationFrame(tick);
      }
    };

    window.addEventListener("mousemove", onMove);
    animating = true;
    raf = requestAnimationFrame(tick);

    return () => {
      window.removeEventListener("mousemove", onMove);
      cancelAnimationFrame(raf);
    };
  }, []);

  // Hide on auth page to keep it focused
  if (loc.pathname === "/auth") return null;

  return (
    <div ref={ref} aria-hidden className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
      {items.map((it, i) => (
        <div
          key={i}
          className="absolute floaty"
          style={{
            left: it.x,
            top: it.y,
            transform: `translate(calc(var(--mx,0) * ${it.depth}px), calc(var(--my,0) * ${it.depth}px))`,
            color: it.color,
            opacity: 0.55,
            '--r': `${it.rot}deg`
          }}
        >
          <div style={{ transform: `rotate(${it.rot}deg)` }}>
            <it.Icon size={it.size} strokeWidth={1.4} />
          </div>
        </div>
      ))}
      {equations.map((eq, i) => (
        <div key={`eq-${i}`} className="absolute equation-watermark" style={{ left: eq.x, top: eq.y }}>{eq.t}</div>
      ))}
      {/* SVG pencil-line stroke across hero */}
      <svg className="absolute -z-[1] inset-x-0 top-[120px] w-full h-32 opacity-50" viewBox="0 0 1200 120" preserveAspectRatio="none">
        <defs>
          <linearGradient id="penGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="hsl(182 64% 36%)" stopOpacity="0" />
            <stop offset="30%" stopColor="hsl(182 64% 36%)" stopOpacity="0.8" />
            <stop offset="70%" stopColor="hsl(26 86% 56%)" stopOpacity="0.8" />
            <stop offset="100%" stopColor="hsl(26 86% 56%)" stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d="M0 60 C 200 10, 400 110, 600 60 S 1000 10, 1200 60" stroke="url(#penGrad)" strokeWidth="2" fill="none" strokeDasharray="3 8" strokeLinecap="round"/>
      </svg>
    </div>
  );
}
