import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Mic, Languages, Phone, Sparkles, Users, GraduationCap, BookOpen, ShieldCheck, Star, ChevronDown, Activity, MessagesSquare, Headphones } from "lucide-react";
import Avatar3D, { AVATAR_VARIANTS } from "@/components/Avatar3D";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";

const USE_CASES = [
  { Icon: GraduationCap, title: "Admissions Triage", text: "Answers application timelines, eligibility, document checklists — in 95+ languages." },
  { Icon: BookOpen,      title: "Course Counseling", text: "Explains majors, electives, prerequisites and credit transfers conversationally." },
  { Icon: ShieldCheck,   title: "Financial Aid",     text: "Walks callers through scholarships, deadlines and verifies eligibility securely." },
  { Icon: Headphones,    title: "Student Helpdesk",  text: "24/7 hostel, ID, transport, and exam queries with smart escalation to humans." }
];

const STEPS = [
  { n: "01", t: "Caller dials in", d: "Twilio / SIP routes the PSTN call to Aether's gateway with sub-200ms handshake." },
  { n: "02", t: "Voice → Intent",  d: "Whisper-v3 transcribes; Llama 3 (Groq) infers intent + extracts entities in <500ms." },
  { n: "03", t: "Avatar responds", d: "ElevenLabs TTS streams audio while the 3D avatar lip-syncs in the web client." },
  { n: "04", t: "Log & analyze",  d: "Sentiment, drop-off, deflection, and outcomes land in your analytics console." }
];

const FAQ = [
  { q: "Do students need an app?", a: "No — anyone can simply call a local DID number. The web avatar is for visual interactions on the portal." },
  { q: "Which languages are supported?", a: "95+ including English, Hindi, Bengali, Tamil, Telugu, Spanish, French, Arabic, Mandarin, Japanese, Korean, Swahili and Portuguese." },
  { q: "How is data handled?", a: "Conversations are encrypted at rest (AES-256) and in transit (TLS 1.3). PII is auto-redacted and FERPA-aligned." },
  { q: "Can it transfer to a human?", a: "Yes — contextual transfer with full transcript handover to your existing ACD/queue." }
];

export default function Landing() {
  const [variant, setVariant] = useState("aria");
  const [speaking, setSpeaking] = useState(true);
  const heroRef = useRef(null);

  useEffect(() => {
    // Toggle speaking demo loop
    const id = setInterval(() => setSpeaking((s) => !s ? true : Math.random() > 0.3), 4200);
    return () => clearInterval(id);
  }, []);

  // Lightweight intersection-based reveal
  useEffect(() => {
    const els = document.querySelectorAll("[data-reveal]");
    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => {
        if (e.isIntersecting) {
          e.target.classList.add("animate-fade-up");
          io.unobserve(e.target);
        }
      });
    }, { threshold: 0.12 });
    els.forEach(el => io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <div className="relative">
      {/* HERO */}
      <section ref={heroRef} className="relative pt-10 lg:pt-20 pb-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 relative" data-reveal>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-paper border border-border text-xs font-mono uppercase tracking-[0.18em]">
              <span className="h-2 w-2 rounded-full bg-success animate-pulse" />
              <span>Live telephony • 95+ languages</span>
            </div>
            <h1 className="mt-6 font-display text-5xl sm:text-6xl lg:text-7xl text-ink leading-[0.95]">
              A 3D campus<br/>
              receptionist that <span className="pencil-underline text-primary">actually listens.</span>
            </h1>
            <p className="mt-6 text-base sm:text-lg text-muted-foreground max-w-xl">
              Aether is a telephony-native voice AI with a real-time animated avatar. Built for universities to handle admissions, helpdesk and student services in any language — warm, fast, and unmistakably human.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/app" className="group inline-flex items-center gap-2 rounded-full bg-gradient-primary text-primary-foreground px-6 py-3.5 text-sm font-medium shadow-elegant btn-skeu-press">
                <Sparkles className="h-4 w-4" /> Try the live demo
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              </Link>
              <Link to="/auth" className="inline-flex items-center gap-2 rounded-full bg-paper text-ink border border-border px-6 py-3.5 text-sm font-medium hover:bg-muted">
                Sign in
              </Link>
              <div className="flex items-center gap-2 text-xs font-mono text-muted-foreground uppercase tracking-[0.18em] ml-2">
                <Phone className="h-3.5 w-3.5" /> Avg latency <span className="text-ink">340ms</span>
              </div>
            </div>
            {/* trust strip */}
            <div className="mt-10 grid grid-cols-3 gap-6 max-w-md">
              {[{k: "24/7", v: "Available"}, {k: "95+", v: "Languages"}, {k: "88.2%", v: "CSAT positive"}].map((s) => (
                <div key={s.k}>
                  <div className="font-display text-3xl text-ink">{s.k}</div>
                  <div className="text-xs text-muted-foreground">{s.v}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Avatar stage */}
          <div className="lg:col-span-6 relative" data-reveal>
            <div className="relative">
              <div className="absolute -inset-6 rounded-[2rem] bg-gradient-hero blur-2xl opacity-80" />
              <div className="relative glass rounded-[2rem] p-3 sm:p-4">
                <div className="rounded-[1.5rem] overflow-hidden bg-[hsl(36_55%_96%)] relative">
                  <Avatar3D variant={variant} speaking={speaking} height={520} />
                  {/* HUD top */}
                  <div className="absolute top-3 left-3 right-3 flex items-center justify-between text-[10px] font-mono uppercase tracking-[0.2em]">
                    <span className="px-2.5 py-1 rounded-full bg-paper/80 border border-border text-ink">LIVE • PSTN</span>
                    <span className="px-2.5 py-1 rounded-full bg-paper/80 border border-border text-ink flex items-center gap-1.5">
                      <Activity className="h-3 w-3 text-success"/> 340ms
                    </span>
                  </div>
                  {/* HUD bottom */}
                  <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between">
                    <div className="px-3 py-2 rounded-2xl bg-paper/85 border border-border text-xs">
                      <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">{AVATAR_VARIANTS[variant].role}</div>
                      <div className="font-display text-lg leading-tight text-ink">{AVATAR_VARIANTS[variant].name}</div>
                    </div>
                    <button onClick={() => setSpeaking(s => !s)} className={"h-12 w-12 rounded-full grid place-items-center text-primary-foreground shadow-elegant " + (speaking ? "bg-accent pulse-ring" : "bg-gradient-primary")}>
                      <Mic className="h-5 w-5" />
                    </button>
                  </div>
                </div>
              </div>
              {/* variant switcher */}
              <div className="mt-4 flex items-center gap-2 justify-center">
                {Object.entries(AVATAR_VARIANTS).map(([key, v]) => (
                  <button key={key} onClick={() => setVariant(key)} className={"group rounded-2xl px-3 py-2 border text-xs transition-all " + (variant === key ? "bg-ink text-cream border-ink" : "bg-paper border-border hover:bg-muted")}>
                    <div className="flex items-center gap-2">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ background: v.skin, boxShadow: `0 0 0 2px ${v.hair}` }} />
                      <span className="font-display text-base leading-none">{v.name}</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="scribble-divider max-w-5xl mx-auto" />

      {/* PROBLEM */}
      <section className="relative py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="max-w-3xl" data-reveal>
            <div className="overline">The wall of inefficiency</div>
            <h2 className="mt-3 font-display text-4xl sm:text-5xl text-ink leading-tight">Campus support is broken into <em className="text-accent">two bad choices</em>.</h2>
            <p className="mt-4 text-muted-foreground">Expensive human desks that close at 5pm, or robotic chatbots that can't even pronounce your students' names. Aether is the third path — voice-first, visually present, and contextually intelligent.</p>
          </div>
          <div className="mt-12 grid md:grid-cols-3 gap-5">
            {[
              { t: "Robotic chatbots", d: "Stilted answers, no empathy, hallucinated facts. Students churn.", v: "—78%", l: "engagement" },
              { t: "Human-only desks", d: "Closed evenings, weekends and holidays — when students need answers most.",  v: "$214", l: "per-call cost" },
              { t: "Text-only support", d: "No trust, no tone, no triage. Visual + voice is how humans actually decide.", v: "3.8x", l: "trust uplift" }
            ].map((c) => (
              <Card key={c.t} className="paper-card relative overflow-hidden flex flex-col">
                <CardContent className="p-6 flex flex-col h-full">
                  <div className="flex items-start justify-between">
                    <div className="font-display text-xl text-ink">{c.t}</div>
                    <Badge variant="outline" className="border-accent/50 text-accent bg-accent/10">{c.v}</Badge>
                  </div>
                  <p className="mt-3 text-sm text-muted-foreground">{c.d}</p>
                  <div className="mt-auto pt-6 text-[10px] font-mono uppercase tracking-[0.2em] text-muted-foreground">{c.l}</div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* FEATURES BENTO */}
      <section className="relative py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4" data-reveal>
            <div>
              <div className="overline">Integrated intelligence</div>
              <h2 className="mt-3 font-display text-4xl sm:text-5xl text-ink">Built on giants. Tuned for campuses.</h2>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">
              <span className="px-2.5 py-1 rounded-full bg-paper border border-border">Twilio</span>
              <span className="px-2.5 py-1 rounded-full bg-paper border border-border">Groq</span>
              <span className="px-2.5 py-1 rounded-full bg-paper border border-border">Whisper</span>
              <span className="px-2.5 py-1 rounded-full bg-paper border border-border">ElevenLabs</span>
            </div>
          </div>

          <div className="mt-10 grid grid-cols-12 gap-5">
            {/* big card with avatar */}
            <div className="col-span-12 lg:col-span-7 paper-card overflow-hidden relative" data-reveal>
              <div className="grid sm:grid-cols-2 gap-4 p-6">
                <div className="flex flex-col h-full">
                  <Mic className="h-7 w-7 text-primary" />
                  <div className="mt-3 font-display text-2xl text-ink">Lip-synced 3D presence</div>
                  <p className="mt-2 text-sm text-muted-foreground">A genuine, browser-rendered 3D character with micro-expressions, blink and gaze — not a video, not a static image.</p>
                  <ul className="mt-4 space-y-2 text-sm text-foreground">
                    {["Real-time mouth amplitude", "Cursor-driven gaze", "Idle breathing & blink", "Hot-swappable identities"].map(x => (
                      <li key={x} className="flex items-start gap-2"><span className="h-1.5 w-1.5 mt-2 rounded-full bg-accent"/> {x}</li>
                    ))}
                  </ul>
                  <div className="mt-auto pt-6">
                    <Link to="/app" className="inline-flex items-center gap-2 text-sm font-medium text-primary hover:underline">
                      Open conversation <ArrowRight className="h-4 w-4"/>
                    </Link>
                  </div>
                </div>
                <div className="rounded-2xl bg-gradient-warm overflow-hidden relative min-h-[280px]">
                  <Avatar3D variant="maya" speaking={speaking} height={320} showHalo={false} showParticles={false} />
                </div>
              </div>
            </div>

            {/* multi-lingual */}
            <div className="col-span-12 lg:col-span-5 paper-card p-6 relative" data-reveal>
              <Languages className="h-7 w-7 text-primary" />
              <div className="mt-3 font-display text-2xl text-ink">Polyglot core</div>
              <p className="mt-2 text-sm text-muted-foreground">Accent-adaptive voice across 95+ languages. The avatar maintains intent across code-switching mid-sentence.</p>
              <div className="mt-5 flex flex-wrap gap-1.5">
                {["हिन्दी","English","ไทย","中文","Español","عربي","বাংলা","Français","日本語","ನನ್ನನ","Português","한국어","Deutsch","તમિળ"].map(t => (
                  <span key={t} className="text-xs px-2.5 py-1 rounded-full bg-muted text-ink border border-border">{t}</span>
                ))}
              </div>
              <div className="mt-6 grid grid-cols-3 gap-3">
                {[{k:"<500ms",v:"E2E latency"},{k:"99.95%",v:"Uptime SLA"},{k:"AES-256",v:"Encryption"}].map(s => (
                  <div key={s.k} className="rounded-xl bg-paper border border-border p-3">
                    <div className="font-display text-lg text-ink">{s.k}</div>
                    <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{s.v}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* telephony native */}
            <div className="col-span-12 lg:col-span-4 paper-card p-6 flex flex-col" data-reveal>
              <Phone className="h-7 w-7 text-primary" />
              <div className="mt-3 font-display text-2xl text-ink">Telephony native</div>
              <p className="mt-2 text-sm text-muted-foreground">Connect your PSTN / SIP trunk with a single webhook. DID provisioning, call routing, and barge-in built in.</p>
              <div className="mt-4 rounded-xl border border-border bg-paper p-3 font-mono text-[11px] text-foreground overflow-hidden">
                <div className="text-muted-foreground">$ aether sip-trunk attach</div>
                <div>→ trunk_lyceum.aether … <span className="text-success">OK</span></div>
                <div>→ inbound DID +1 415 222 … <span className="text-success">routed</span></div>
              </div>
              <div className="mt-auto pt-6"><Link to="/telephony" className="text-sm font-medium text-primary inline-flex items-center gap-2 hover:underline">Telephony engine <ArrowRight className="h-4 w-4"/></Link></div>
            </div>

            {/* analytics */}
            <div className="col-span-12 lg:col-span-4 paper-card p-6 flex flex-col" data-reveal>
              <Activity className="h-7 w-7 text-primary" />
              <div className="mt-3 font-display text-2xl text-ink">Sentiment & outcomes</div>
              <p className="mt-2 text-sm text-muted-foreground">Every call scored for intent, sentiment and resolution. Dashboards mirror your registrar KPIs.</p>
              <div className="mt-4 grid grid-cols-3 gap-2">
                {[{c:"bg-success",h:60},{c:"bg-accent",h:42},{c:"bg-primary",h:78},{c:"bg-sage",h:32},{c:"bg-accent",h:55},{c:"bg-primary",h:88}].map((b,i)=>(
                  <div key={i} className="h-24 rounded-lg bg-muted overflow-hidden flex items-end">
                    <div className={"w-full " + b.c} style={{ height: b.h + "%" }} />
                  </div>
                ))}
              </div>
              <div className="mt-auto pt-6"><Link to="/analytics" className="text-sm font-medium text-primary inline-flex items-center gap-2 hover:underline">Open analytics <ArrowRight className="h-4 w-4"/></Link></div>
            </div>

            {/* humans in the loop */}
            <div className="col-span-12 lg:col-span-4 paper-card p-6 flex flex-col" data-reveal>
              <Users className="h-7 w-7 text-primary" />
              <div className="mt-3 font-display text-2xl text-ink">Humans, on demand</div>
              <p className="mt-2 text-sm text-muted-foreground">When Aether senses confusion or anger, it routes to a human staff member with the full transcript and emotion context.</p>
              <div className="mt-4 flex items-center gap-2">
                {["R","V","M","+3"].map((s,i)=>(
                  <div key={i} className="h-9 w-9 rounded-full grid place-items-center text-xs font-mono border-2 border-paper -ml-2 first:ml-0 bg-gradient-primary text-primary-foreground">{s}</div>
                ))}
                <span className="text-xs text-muted-foreground ml-2">6 advisors on call</span>
              </div>
              <div className="mt-auto pt-6"><Link to="/integrations" className="text-sm font-medium text-primary inline-flex items-center gap-2 hover:underline">View handoffs <ArrowRight className="h-4 w-4"/></Link></div>
            </div>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="relative py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="text-center max-w-2xl mx-auto" data-reveal>
            <div className="overline">How it works</div>
            <h2 className="mt-3 font-display text-4xl sm:text-5xl text-ink">From dial tone to delight — in four breaths.</h2>
          </div>
          <div className="mt-12 relative">
            {/* connector */}
            <svg className="hidden md:block absolute left-0 right-0 top-12 h-12 w-full" viewBox="0 0 1200 80" preserveAspectRatio="none">
              <path d="M0 40 Q 300 0 600 40 T 1200 40" stroke="hsl(var(--accent))" strokeWidth="2" fill="none" strokeDasharray="4 8" />
            </svg>
            <div className="grid md:grid-cols-4 gap-5 relative">
              {STEPS.map((s, i) => (
                <div key={s.n} className="paper-card p-5 flex flex-col" data-reveal>
                  <div className="flex items-center justify-between">
                    <div className="font-mono text-xs uppercase tracking-[0.2em] text-muted-foreground">{s.n}</div>
                    <div className="h-7 w-7 rounded-full bg-gradient-primary grid place-items-center text-primary-foreground text-xs font-mono">{i+1}</div>
                  </div>
                  <div className="mt-3 font-display text-xl text-ink">{s.t}</div>
                  <div className="mt-2 text-sm text-muted-foreground">{s.d}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* USE CASES */}
      <section className="relative py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-3" data-reveal>
            <div>
              <div className="overline">Use cases</div>
              <h2 className="mt-3 font-display text-4xl sm:text-5xl text-ink">A campus, on the line.</h2>
            </div>
            <Tabs defaultValue="undergrad" className="">
              <TabsList className="bg-paper border border-border">
                <TabsTrigger value="undergrad">Undergrad</TabsTrigger>
                <TabsTrigger value="grad">Graduate</TabsTrigger>
                <TabsTrigger value="alumni">Alumni</TabsTrigger>
              </TabsList>
              <TabsContent value="undergrad" />
              <TabsContent value="grad" />
              <TabsContent value="alumni" />
            </Tabs>
          </div>
          <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {USE_CASES.map(u => (
              <Card key={u.title} className="paper-card group hover:-translate-y-1 transition-transform">
                <CardContent className="p-6 flex flex-col h-full">
                  <div className="h-11 w-11 rounded-2xl bg-accent/15 text-accent grid place-items-center"><u.Icon className="h-5 w-5" /></div>
                  <div className="mt-4 font-display text-xl text-ink">{u.title}</div>
                  <p className="mt-2 text-sm text-muted-foreground">{u.text}</p>
                  <div className="mt-auto pt-5 text-xs font-mono uppercase tracking-[0.18em] text-primary inline-flex items-center gap-1.5">
                    Learn more <ArrowRight className="h-3.5 w-3.5"/>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* TESTIMONIALS */}
      <section className="relative py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 grid lg:grid-cols-3 gap-5">
          {[
            { n: "Dr. Anika Rao", r: "Dean of Admissions, Bay State University", q: "Aether handled 12,400 inquiries during application week. Our human team finally focused on the conversations that mattered." },
            { n: "Marcus Reyes", r: "Director of Student Services", q: "The avatar isn't a gimmick. It rebuilt trust with families who had been ghosted by our old IVR for years." },
            { n: "Prof. Lim Wei", r: "Registrar, Riverside College", q: "It speaks Mandarin to my mother better than I do. Quietly transformative." }
          ].map((t, i) => (
            <Card key={i} className="paper-card" data-reveal>
              <CardContent className="p-6 flex flex-col h-full">
                <div className="flex gap-1 text-accent">{Array.from({length: 5}).map((_,j)=><Star key={j} className="h-4 w-4 fill-current"/>)}</div>
                <p className="mt-4 text-foreground/90">“{t.q}”</p>
                <div className="mt-auto pt-6 flex items-center gap-3">
                  <div className="h-10 w-10 rounded-full bg-gradient-primary text-primary-foreground grid place-items-center font-mono text-sm">{t.n.split(" ").map(s=>s[0]).join("")}</div>
                  <div>
                    <div className="font-display text-base text-ink leading-tight">{t.n}</div>
                    <div className="text-xs text-muted-foreground">{t.r}</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section className="relative py-20">
        <div className="mx-auto max-w-3xl px-5 sm:px-8" data-reveal>
          <div className="text-center">
            <div className="overline">Frequently Asked</div>
            <h2 className="mt-3 font-display text-4xl sm:text-5xl text-ink">Questions, answered.</h2>
          </div>
          <Accordion type="single" collapsible className="mt-10 paper-card divide-y divide-border">
            {FAQ.map((f, i) => (
              <AccordionItem key={i} value={"i"+i} className="px-5">
                <AccordionTrigger className="text-left font-display text-lg text-ink hover:no-underline">
                  <span className="flex items-center gap-3">
                    <span className="h-7 w-7 rounded-full bg-accent/15 text-accent grid place-items-center text-xs font-mono">{String(i+1).padStart(2,"0")}</span>
                    {f.q}
                  </span>
                </AccordionTrigger>
                <AccordionContent className="text-muted-foreground pb-4">{f.a}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </section>

      {/* CTA */}
      <section className="relative py-20">
        <div className="mx-auto max-w-6xl px-5 sm:px-8">
          <div className="glass-ink rounded-[2rem] p-10 sm:p-14 grid lg:grid-cols-12 gap-8 items-center relative overflow-hidden">
            <div className="lg:col-span-7">
              <div className="overline text-cream/70">Schedule a demo</div>
              <h3 className="mt-3 font-display text-4xl sm:text-5xl text-cream leading-tight">Replace your hold music with a <em className="text-accent">conversation</em>.</h3>
              <p className="mt-3 text-cream/80 max-w-xl">A 20-minute walkthrough with your own pilot DID number, voice samples, and analytics dashboard. No commitment.</p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link to="/auth" className="inline-flex items-center gap-2 rounded-full bg-accent text-accent-foreground px-6 py-3.5 text-sm font-medium btn-skeu-press">
                  <MessagesSquare className="h-4 w-4"/> Book your pilot
                </Link>
                <Link to="/app" className="inline-flex items-center gap-2 rounded-full border border-cream/30 text-cream px-6 py-3.5 text-sm font-medium hover:bg-cream/10">
                  Try in-browser <ArrowRight className="h-4 w-4"/>
                </Link>
              </div>
            </div>
            <div className="lg:col-span-5">
              <div className="rounded-2xl bg-cream/5 border border-cream/15 p-5 font-mono text-[12px] text-cream/85 leading-relaxed">
                <div className="text-cream/60">// quickstart — dial test</div>
                <div>curl -X POST aether.ai/api/sessions \</div>
                <div className="pl-4">-H "Authorization: Bearer lyceum_***" \</div>
                <div className="pl-4">-d '{"{"}"agent":"aria-en","dial":"+14152221111"{"}"}'</div>
                <div className="text-success mt-2">→ session: sx_2026_ARI_8821 OK</div>
                <div className="text-cream/60 mt-2">// listening on +1 (415) 222-1111</div>
              </div>
            </div>
            <ChevronDown className="hidden lg:block absolute bottom-4 right-6 h-5 w-5 text-cream/40 animate-bounce"/>
          </div>
        </div>
      </section>
    </div>
  );
}
