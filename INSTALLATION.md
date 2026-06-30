# Aether — Local Setup & Design System Replication Guide

> A complete walkthrough to clone, install, run and re-style the **Aether AI Avatar Customer Support** platform on your own laptop, and to replicate the exact warm-scholarly visual language in any other React project.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Clone & Install](#2-clone--install)
3. [Environment Variables](#3-environment-variables)
4. [Running Locally](#4-running-locally)
5. [Project Structure](#5-project-structure)
6. [Design System — Token Reference](#6-design-system--token-reference)
7. [Typography](#7-typography)
8. [Component Patterns](#8-component-patterns)
9. [The 3D Avatar — Architecture](#9-the-3d-avatar--architecture)
10. [Replicating the Look in Another Project](#10-replicating-the-look-in-another-project)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Prerequisites

| Tool | Version | Notes |
|---|---|---|
| **Node.js** | `>= 20.x` | Required for React 19 + R3F v9 |
| **Yarn** | `>= 1.22` (classic) | The project does **NOT** use npm. `yarn` only. |
| **Python** | `>= 3.11` | Only required if you also want to run the backend; the frontend is fully standalone. |
| **MongoDB** | `>= 6.x` | Optional for the prototype; required when wiring the production backend. |
| **Git** | latest | |

Verify:

```bash
node --version    # v20.x or later
yarn --version    # 1.22.x
python --version  # 3.11+
```

---

## 2. Clone & Install

```bash
git clone https://github.com/<your-org>/aether.git
cd aether
```

### Frontend

```bash
cd frontend
yarn install
```

This installs:

- **Core** — `react@19`, `react-dom@19`, `react-router-dom@7`, `craco`
- **3D** — `three@^0.160`, `@react-three/fiber@^9`, `@react-three/drei@^9.122`
- **Animation** — `gsap@^3`, `framer-motion`
- **UI** — Tailwind, shadcn/ui primitives (in `src/components/ui`), Radix, `lucide-react`
- **Data viz** — `recharts`
- **Misc** — `sonner` (toasts), `class-variance-authority`, `clsx`, `tailwind-merge`

### Backend (optional, only if you wire up FastAPI later)

```bash
cd ../backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## 3. Environment Variables

### `frontend/.env`

```bash
# The frontend NEVER hardcodes URLs. Always REACT_APP_BACKEND_URL.
REACT_APP_BACKEND_URL=http://localhost:8001
WDS_SOCKET_PORT=443      # required for Webpack dev server over reverse proxy
```

### `backend/.env`

```bash
MONGO_URL=mongodb://localhost:27017
DB_NAME=aether_dev

# Real-time AI providers (only required once backend is wired)
GROQ_API_KEY=...
ELEVENLABS_API_KEY=...
DEEPGRAM_API_KEY=...
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=+15550101
```

> ⚠️ Do **not** put secrets in `frontend/.env` — they're shipped to the browser. All secrets live in the backend env.

---

## 4. Running Locally

### Option A — Supervisor (replicates the cloud env)

```bash
sudo supervisorctl restart all
sudo supervisorctl status
# frontend  RUNNING   pid …
# backend   RUNNING   pid …
# mongodb   RUNNING   pid …
```

Open `http://localhost:3000`.

### Option B — Manual

```bash
# Terminal 1 — frontend
cd frontend
yarn start

# Terminal 2 — backend (optional)
cd backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# Terminal 3 — mongo (optional)
mongod --dbpath ./data
```

### Verifying the build

```bash
cd frontend
yarn build      # production build to /build
```

You should see `Compiled successfully` (with at most warnings about source maps — these are silenced for R3F).

---

## 5. Project Structure

```
aether/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.js                 # Router + layout shell
│   │   ├── App.css                # Minimal app-level styles
│   │   ├── index.css              # ★ Design tokens, base styles, utility classes
│   │   ├── index.js               # ReactDOM.createRoot
│   │   ├── lib/utils.js           # cn() helper (clsx + tailwind-merge)
│   │   ├── hooks/
│   │   ├── components/
│   │   │   ├── Layout.jsx         # Nav + Footer + global decor
│   │   │   ├── FloatingDecor.jsx  # Books / pencils / equations parallax
│   │   │   ├── Avatar3D.jsx       # ★ The procedural 3D avatar (R3F)
│   │   │   └── ui/                # shadcn primitives (button, card, …)
│   │   └── pages/
│   │       ├── Landing.jsx
│   │       ├── Auth.jsx
│   │       ├── Conversation.jsx
│   │       ├── Telephony.jsx
│   │       ├── Analytics.jsx
│   │       ├── ApiDocs.jsx
│   │       ├── Integrations.jsx
│   │       └── PromptStudio.jsx   # ★ Per-avatar prompt engineering UI
│   ├── tailwind.config.js         # ★ Maps CSS vars → Tailwind tokens
│   ├── craco.config.js            # Webpack overrides (source-map noise filter)
│   └── package.json
├── backend/                       # FastAPI server (see BACKEND.md)
├── INSTALLATION.md                # ← you are here
└── BACKEND.md
```

---

## 6. Design System — Token Reference

> **Golden rule:** never hardcode colors. Everything is a token in `src/index.css` and surfaced via `tailwind.config.js`.

### Palette philosophy

A *warm scholarly* palette — **deep teal × warm amber × sage × cream**. Zero pink, zero purple, zero pure black. Soft *and* bold.

```css
:root {
  /* —— Surface —— */
  --background: 36 42% 96%;     /* warm cream  */
  --foreground: 215 32% 14%;    /* deep ink (never pure black) */
  --card:       38 55% 98%;
  --popover:    38 55% 98%;
  --paper:      38 60% 98%;
  --cream:      36 50% 95%;

  /* —— Brand —— */
  --primary:        182 64% 26%;  /* deep teal — "chalkboard slate seen through water" */
  --primary-glow:   182 52% 46%;
  --accent:          26 86% 56%;  /* warm amber — books at golden hour */
  --secondary:      146 22% 84%;  /* soft sage */
  --sage:           146 26% 50%;
  --ink:            215 38% 13%;

  /* —— State —— */
  --success:        152 55% 36%;
  --warning:         35 92% 50%;
  --destructive:      0 68% 50%;
  --muted:           35 28% 91%;
  --muted-foreground: 215 14% 38%;

  --border: 32 22% 84%;
  --input:  32 22% 84%;
  --ring:   182 64% 26%;

  /* —— Charts —— */
  --chart-1: 182 64% 36%;
  --chart-2:  26 86% 56%;
  --chart-3: 146 35% 45%;
  --chart-4: 215 60% 40%;
  --chart-5:  35 80% 55%;

  /* —— Radius / Shadows —— */
  --radius: 0.85rem;
  --shadow-soft:    0 8px 24px -8px hsl(215 30% 20% / 0.12);
  --shadow-elegant: 0 20px 50px -20px hsl(182 64% 22% / 0.28);
  --shadow-glow:    0 0 40px hsl(26 86% 56% / 0.25);

  /* —— Composed gradients (used sparingly) —— */
  --gradient-warm:    linear-gradient(135deg, hsl(36 60% 94%) 0%, hsl(28 70% 88%) 60%, hsl(146 22% 86%) 100%);
  --gradient-primary: linear-gradient(135deg, hsl(182 64% 26%) 0%, hsl(182 52% 46%) 100%);
  --gradient-accent:  linear-gradient(135deg, hsl(26 86% 56%) 0%, hsl(35 92% 64%) 100%);
  --gradient-hero:    radial-gradient(ellipse at 20% 10%, hsl(26 86% 80% / 0.55), transparent 55%),
                      radial-gradient(ellipse at 80% 30%, hsl(182 52% 70% / 0.5),  transparent 60%),
                      radial-gradient(ellipse at 50% 90%, hsl(146 35% 75% / 0.45), transparent 60%),
                      hsl(36 50% 96%);

  --transition-smooth: 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}
```

### Critical rules

1. **HSL space-separated only** — `220 76% 48%`, never `hsl(220, 76%, 48%)` and never `#rrggbb`.
2. **Gradients ≤ 20%** of any viewport.
3. **No `text-white` / `bg-blue-500`** in components — use `text-foreground`, `bg-primary`, etc.

---

## 7. Typography

Three families. Combined to evoke an *academic press meets modern voice-AI lab*.

| Use | Family | Why |
|---|---|---|
| Display headings | **Instrument Serif** | High contrast, scholarly, italics shimmer at large sizes |
| Body & UI | **Manrope** | Warm geometric sans, excellent legibility at 12–16 px |
| Code & overlines | **JetBrains Mono** | Tech credibility, used for `overline` labels at 10 px / 0.18 em tracking |

Loaded via Google Fonts in `index.css`:

```css
@import url("https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Manrope:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap");
```

### Hierarchy

| Class | Mobile → Desktop |
|---|---|
| `font-display text-5xl sm:text-6xl lg:text-7xl` | Hero H1 |
| `font-display text-4xl sm:text-5xl` | Section H2 |
| `font-display text-2xl` | Card H3 |
| body | `text-sm` / `text-base` |
| `overline` utility | 10 px JetBrains Mono, uppercase, 0.24 em tracking |

---

## 8. Component Patterns

### 8.1 The signature `.paper-card`

```css
.paper-card {
  background: linear-gradient(180deg, hsl(38 60% 99%), hsl(36 45% 96%));
  border: 1px solid hsl(32 22% 86%);
  border-radius: var(--radius);
  box-shadow: 0 1px 0 hsl(0 0% 100%) inset,
              0 18px 40px -22px hsl(215 30% 20% / 0.18);
}
```

A subtly skeuomorphic "stationery" card — paper-warm fill, hairline border, faint top highlight, and a soft cast shadow. Use for every primary container.

### 8.2 Glass surfaces

```css
.glass {
  background: linear-gradient(180deg, hsl(38 60% 99% / 0.78), hsl(38 60% 98% / 0.55));
  backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid hsl(36 30% 86% / 0.8);
}
.glass-ink {
  background: linear-gradient(180deg, hsl(215 40% 16% / 0.92), hsl(215 38% 12% / 0.88));
  backdrop-filter: blur(18px) saturate(140%);
  color: hsl(var(--cream));
}
```

Use `.glass` for hero containers around the 3D avatar; `.glass-ink` for the dark CTA section that closes the landing page.

### 8.3 Pencil underline

```css
.pencil-underline::after {
  content: "";
  position: absolute; left: 0; right: 0; bottom: -6px; height: 8px;
  background: url("data:image/svg+xml;utf8,<svg …><path d='M2 5 Q 50 1 100 4 T 198 3' stroke='%23E27530' stroke-width='2.2' fill='none' stroke-linecap='round'/></svg>") no-repeat center / 100% 100%;
}
```

Hand-drawn amber underline that gives any word a "highlighted in a notebook" feel.

### 8.4 Scribble divider

```css
.scribble-divider {
  height: 14px;
  background: url("…dashed sine-wave SVG…") repeat-x center / 400px 14px;
  opacity: 0.55;
}
```

### 8.5 Overlines

```css
.overline {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: hsl(var(--muted-foreground));
}
```

### 8.6 Button skeu press

```css
.btn-skeu-press { transition: transform .15s ease, box-shadow .15s ease; }
.btn-skeu-press:active { transform: translateY(1px) scale(0.99); }
```

Apply alongside `shadow-elegant` to all primary CTAs.

### 8.7 Pulse ring (mic active)

```css
.pulse-ring { box-shadow: 0 0 0 0 hsl(26 86% 56% / 0.55); animation: pulseRing 2.4s cubic-bezier(0.4,0,0.6,1) infinite; }
@keyframes pulseRing {
  70%  { box-shadow: 0 0 0 28px hsl(26 86% 56% / 0); }
  100% { box-shadow: 0 0 0 0    hsl(26 86% 56% / 0); }
}
```

### 8.8 Floating decor

`FloatingDecor.jsx` runs a `requestAnimationFrame` loop that smooths a mouse vector and applies a depth-scaled translate to each item (books, pencils, sigma symbols, equations). The loop also draws a dashed pencil-stroke SVG behind the hero.

---

## 9. The 3D Avatar — Architecture

`components/Avatar3D.jsx` is a fully procedural head built from R3F primitives — no GLB, no external model server.

```
<Canvas camera={[0, 0.05, 6.4], fov: 22}>
  <fog />
  <ambientLight />
  <directionalLight×2 />
  <Float>
    <HeadModel>
      skull · chin · hair-cap · hair-fringe · hair-tufts · ears
      brows  · eyes (whites + iris + pupil + highlight + lid plane)
      nose · mouth (animated) · cheeks · torso · neck · collar
    </HeadModel>
  </Float>
  <HaloRing />
  <FloatingChalk />
  <ContactShadows />
</Canvas>
```

### Animation loop (`useFrame`)

| Behavior | Source |
|---|---|
| **Idle breathing** | `group.position.y = sin(t × 1.2) × 0.04` |
| **Cursor gaze** | `head.rotation.{y,x}` eased toward `mouse × 0.55` |
| **Eye tracking** | Iris X/Y offset by mouse × 0.025 |
| **Blink** | Stochastic schedule, lid plane scales Y from 0.05 → 1.6 with `sin(πp)` opacity ramp |
| **Lip-sync** | Mouth `scale.y = 0.55 + amplitude × 1.4`, smoothed at 0.25 lerp |
| **Brow micro-expression** | Sine on speaking, slower idle |
| **Halo** | Rotates faster + pulses scale when `speaking` |

### Driving the mouth from real audio

In production, replace `useMockAmplitude` with:

```js
function useMicAmplitude(stream) {
  const [amp, setAmp] = useState(0);
  useEffect(() => {
    if (!stream) return;
    const ctx = new AudioContext();
    const src = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;
    src.connect(analyser);
    const data = new Uint8Array(analyser.frequencyBinCount);
    let raf;
    const tick = () => {
      analyser.getByteTimeDomainData(data);
      let sum = 0;
      for (const v of data) { const x = (v - 128) / 128; sum += x * x; }
      setAmp(Math.min(1, Math.sqrt(sum / data.length) * 3));
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => { cancelAnimationFrame(raf); ctx.close(); };
  }, [stream]);
  return amp;
}
```

Feed it the WebRTC inbound TTS stream (avatar speech) for output lip-sync, or the user's mic for input visualisation.

### Variant system

`AVATAR_VARIANTS` is the single source of truth — change skin / hair / lips / eye / outfit / role / language strings to create a new identity. Picked up everywhere: hero, conversation, prompt studio, auth.

---

## 10. Replicating the Look in Another Project

### Step 1 — Bootstrap

```bash
npx create-react-app my-app --template cra-template
cd my-app
yarn add tailwindcss postcss autoprefixer @craco/craco \
         class-variance-authority clsx tailwind-merge \
         lucide-react sonner \
         @radix-ui/react-slot @radix-ui/react-dialog \
         three @react-three/fiber @react-three/drei \
         gsap recharts
npx tailwindcss init -p
```

### Step 2 — Copy three files verbatim

Drop the following from `aether/frontend` into your new project:

1. `src/index.css`         — design tokens + utility layer
2. `tailwind.config.js`    — token → tailwind mapping
3. `src/lib/utils.js`      — `cn()` helper

### Step 3 — Pick & port the shadcn primitives you need

From `src/components/ui/`, copy at minimum:

```
button.jsx  card.jsx  input.jsx  label.jsx
badge.jsx   tabs.jsx  select.jsx  switch.jsx
slider.jsx  scroll-area.jsx  textarea.jsx  accordion.jsx
sonner.jsx
```

> All shadcn primitives consume the semantic tokens — they will adopt your palette automatically.

### Step 4 — Adopt the structural utilities

Copy these utility classes from the `@layer components` block in `index.css`:

- `.paper-card`
- `.glass` and `.glass-ink`
- `.overline`
- `.pencil-underline`
- `.scribble-divider`
- `.equation-watermark`
- `.floaty`
- `.pulse-ring`
- `.btn-skeu-press`
- `.hairline`

### Step 5 — Bring in the decor

`components/FloatingDecor.jsx` — drop in at the root of your layout. Adjust the `items` array to taste; change icons from `lucide-react` to anything in their catalogue.

### Step 6 — Bring in the 3D avatar (optional)

`components/Avatar3D.jsx` is fully standalone. Two notes:

- Set the Canvas style to `background: transparent` and use `gl={{ alpha: true }}` so it sits over the cream page background.
- Configure `craco.config.js` to **silence the source-map-loader warnings** for `@react-three/*`:

```js
webpackConfig.module.rules.forEach((rule) => {
  if (Array.isArray(rule.oneOf)) {
    rule.oneOf.forEach((one) => {
      if (one.enforce === 'pre' && Array.isArray(one.use)) {
        one.use.forEach((u) => {
          if (u.loader && u.loader.includes('source-map-loader')) {
            one.exclude = [/@react-three\//, /three\//, /@mediapipe\//, /scheduler\//, /zustand\//];
          }
        });
      }
    });
  }
});
webpackConfig.ignoreWarnings = [/Failed to parse source map/];
```

### Step 7 — Mind the page background

The body of an Aether page has three layered radial gradients painted on a cream base:

```css
body {
  background-image:
    radial-gradient(ellipse 80% 60% at 80% -10%,  hsl(26 86% 86% / 0.55), transparent 60%),
    radial-gradient(ellipse 70% 50% at -10% 30%,  hsl(182 52% 80% / 0.45), transparent 55%),
    radial-gradient(ellipse 60% 60% at 50% 110%,  hsl(146 28% 80% / 0.4),  transparent 55%);
  background-attachment: fixed;
}
```

These three blobs are what make every page feel "lit from within". Always keep them.

### Step 8 — Test contrast

Run a contrast audit (Lighthouse, axe, or `pa11y`). Every gradient endpoint and every text-over-surface combination should pass WCAG AA (4.5:1 for body, 3:1 for large). The provided palette is engineered to pass.

---

## 11. Troubleshooting

| Symptom | Fix |
|---|---|
| `Cannot read properties of undefined (reading 'ReactCurrentOwner')` | You're on an older R3F (v8). Upgrade to `@react-three/fiber@^9` for React 19 compat. |
| 3D avatar shows but page is black behind it | Your Canvas has `<color attach="background">`. Remove it, set `gl={{ alpha: true }}`, and `style={{ background: 'transparent' }}` on `<Canvas>`. |
| Tailwind colors look broken | You used `rgb()` values inside a `hsl()` wrapper. All CSS variables must be `H S% L%` *only*. |
| Webpack flooded with "Failed to parse source map" | Add the craco exclude block from Step 6. |
| Fonts fail to load | Some corporate networks block Google Fonts. Self-host the WOFF2 files and update the `@import` to a local URL. |
| `yarn build` slow / OOM | `NODE_OPTIONS=--max-old-space-size=4096 yarn build` |

---

## License & Attribution

- The procedural avatar in `Avatar3D.jsx` is original work — no third-party 3D assets are bundled.
- Floating decor icons via [`lucide-react`](https://lucide.dev) (ISC).
- Fonts via Google Fonts (SIL Open Font License / Apache 2.0).
- shadcn/ui primitives — MIT.

Happy hacking. The campus is on the line.
