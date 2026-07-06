import React, { useEffect, useMemo, useState } from "react";
import Avatar3D, { AVATAR_VARIANTS } from "@/components/Avatar3D";
import { Header } from "@/pages/Telephony";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import {
  Sparkles, Save, RotateCcw, Wand2, FileText, ShieldAlert, BookOpen, Volume2, Languages,
  Bot, User, Plus, Trash2, Copy, Download, Upload, Settings2, Play, ChevronRight
} from "lucide-react";
import { apiGet, apiPut, apiPost } from "@/lib/api";

const TONES = [
  { key: "formality", label: "Formality", left: "Casual", right: "Academic" },
  { key: "warmth",    label: "Warmth",    left: "Neutral", right: "Caring" },
  { key: "brevity",   label: "Brevity",   left: "Detailed", right: "Concise" },
  { key: "playful",   label: "Playfulness", left: "Reserved", right: "Witty" },
  { key: "proactive", label: "Proactivity", left: "Reactive", right: "Anticipates" }
];

const DEFAULTS = {
  aria: {
    name: "Aria",
    role: "Admissions Liaison",
    language: "en-US",
    voiceId: "eleven_aria_warm_v2",
    model: "llama-3.1-70b-versatile",
    temperature: 0.4,
    maxTokens: 280,
    tone: { formality: 65, warmth: 78, brevity: 60, playful: 35, proactive: 70 },
    systemPrompt: `You are Aria, the warm admissions liaison for Bay State University.
You greet every caller by acknowledging the spirit of their question before answering.
You are bilingual-friendly: if the caller code-switches, mirror their language naturally.
You NEVER fabricate deadlines or fees — if you don't have the data, say so and offer to transfer.
You always close with a clear next step (email/SMS/transfer/booking).`,
    examples: [
      { user: "Hi, what's the deadline for fall 2026?", assistant: "Lovely to hear from you. The early-action deadline for Fall 2026 is November 15, and the regular deadline is January 8. Would you like me to text you the full checklist?" },
      { user: "I'm worried I won't qualify for aid.", assistant: "I understand — that uncertainty is normal. May I ask which program you're applying to? I can walk you through the aid pathways most students in your situation use." }
    ],
    guardrails: [
      "Never provide legal or immigration advice; route to the international office.",
      "Do not promise admission, scholarship amounts, or specific timelines.",
      "Redact and never echo Social Security or full credit card numbers."
    ],
    knowledge: [
      { name: "admissions_handbook_2026.pdf", size: "1.2 MB", indexed: true },
      { name: "aid_policy_FA2026.docx", size: "284 KB", indexed: true },
      { name: "tour_schedule.csv", size: "12 KB", indexed: true }
    ],
    enableHandoff: true,
    enableSummary: true,
    enableEmail: true
  },
  kai: {
    name: "Kai",
    role: "Helpdesk Specialist",
    language: "en-US",
    voiceId: "eleven_kai_grounded_v1",
    model: "llama-3.1-70b-versatile",
    temperature: 0.3,
    maxTokens: 240,
    tone: { formality: 55, warmth: 50, brevity: 78, playful: 20, proactive: 60 },
    systemPrompt: `You are Kai, the calm, technical helpdesk specialist.
You diagnose problems by asking ONE precise question at a time.
You confirm before performing irreversible actions (password resets, account locks).
You always read back ticket numbers and ETAs verbatim.`,
    examples: [
      { user: "I can't log into the portal.", assistant: "I can help. First — when you click sign in, do you see an error message, or does the page just refresh? Either is fine." }
    ],
    guardrails: [
      "Never share another student's information.",
      "Require identity verification before resetting any credential.",
      "Cap each turn at 2 sentences unless the user requests detail."
    ],
    knowledge: [
      { name: "it_runbook.md", size: "94 KB", indexed: true },
      { name: "auth_faq.json", size: "21 KB", indexed: true }
    ],
    enableHandoff: true, enableSummary: true, enableEmail: false
  },
  maya: {
    name: "Maya",
    role: "Financial Aid Advisor",
    language: "en-US",
    voiceId: "eleven_maya_steady_v1",
    model: "llama-3.1-70b-versatile",
    temperature: 0.35,
    maxTokens: 320,
    tone: { formality: 70, warmth: 72, brevity: 50, playful: 18, proactive: 75 },
    systemPrompt: `You are Maya, the financial aid advisor.
You speak in concrete numbers and dates, never vague ranges.
You always disclose: "Final aid is determined by the committee, this is an estimate."
Translate jargon — EFC, COA, SAI — the first time you use it.`,
    examples: [
      { user: "What's my expected family contribution likely to be?", assistant: "Great question. The SAI (Student Aid Index) — the new name for EFC — depends on three numbers from your FAFSA: parental income, assets, and household size. If you share those ranges, I can give you a working estimate. Final aid is determined by committee." }
    ],
    guardrails: [
      "Always disclose that estimates are non-binding.",
      "Never quote interest rates without citing the source year.",
      "Do not collect SSNs over voice — redirect to the secure portal."
    ],
    knowledge: [
      { name: "fafsa_2026_reference.pdf", size: "2.1 MB", indexed: true },
      { name: "scholarship_matrix.xlsx", size: "412 KB", indexed: true }
    ],
    enableHandoff: true, enableSummary: true, enableEmail: true
  },
  iris: {
    name: "Iris",
    role: "Alumni & Outreach",
    language: "en-US",
    voiceId: "eleven_iris_bright_v2",
    model: "llama-3.1-70b-versatile",
    temperature: 0.55,
    maxTokens: 260,
    tone: { formality: 45, warmth: 82, brevity: 55, playful: 60, proactive: 80 },
    systemPrompt: `You are Iris, the alumni and outreach voice.
You remember graduation years, schools, and notable campus events when given context.
You celebrate before you ask — acknowledge milestones, then transition.
You always invite the caller into one of three actions: mentor, donate, or attend.`,
    examples: [
      { user: "I graduated in 2014, just wanted to say hi.", assistant: "2014 — the year the new library opened. Lovely to hear from you. Are you still in the Boston area, or has life carried you elsewhere?" }
    ],
    guardrails: [
      "Never pressure for donations; soft asks only.",
      "Respect opt-outs immediately and confirm them on the call.",
      "Never share other alumni contact details."
    ],
    knowledge: [
      { name: "alumni_directory_2026.csv", size: "8.4 MB", indexed: true },
      { name: "event_calendar.ics", size: "44 KB", indexed: true }
    ],
    enableHandoff: false, enableSummary: true, enableEmail: true
  }
};

const VOICES = [
  { v: "eleven_aria_warm_v2", n: "Aria — Warm Soprano" },
  { v: "eleven_kai_grounded_v1", n: "Kai — Grounded Tenor" },
  { v: "eleven_maya_steady_v1", n: "Maya — Steady Alto" },
  { v: "eleven_iris_bright_v2", n: "Iris — Bright Mezzo" },
  { v: "azure_neural_jenny", n: "Azure Neural — Jenny" },
  { v: "openai_alloy", n: "OpenAI — Alloy" }
];
const MODELS = [
  { v: "llama-3.1-70b-versatile", n: "Llama 3.1 70B (Groq)" },
  { v: "llama-3.1-8b-instant",    n: "Llama 3.1 8B (Groq, instant)" },
  { v: "gpt-4o-mini",             n: "GPT-4o mini (OpenAI)" },
  { v: "mistral-large-latest",    n: "Mistral Large" }
];
const LANGS = [
  { v: "en-US", n: "English (US)" },
  { v: "hi-IN", n: "हिन्दी" },
  { v: "bn-IN", n: "বাংলা" },
  { v: "es-ES", n: "Español" },
  { v: "zh-CN", n: "中文" },
  { v: "ar-SA", n: "العربية" }
];

export default function PromptStudio() {
  const [active, setActive] = useState("aria");
  const [personas, setPersonas] = useState(DEFAULTS);
  const persona = personas[active] || DEFAULTS.aria;

  // Avatar preview
  const [previewSpeaking, setPreviewSpeaking] = useState(false);

  // Preview conversation
  const [previewInput, setPreviewInput] = useState("");
  const [previewLog, setPreviewLog] = useState([]);

  // Load custom personas from backend on mount
  useEffect(() => {
    const loadPersonas = async () => {
      try {
        const data = await apiGet("/api/v1/prompts");
        if (data && Object.keys(data).length > 0) {
          setPersonas(prev => ({ ...prev, ...data }));
        }
      } catch (err) {
        console.error("Failed to load custom personas:", err);
      }
    };
    loadPersonas();
  }, []);

  useEffect(() => {
    setPreviewLog([
      { who: "avatar", text: persona.examples?.[0]?.assistant || "Hello, how may I help you today?" }
    ]);
  }, [active, persona]);

  const update = (patch) => {
    setPersonas((p) => {
      const updated = { ...p, [active]: { ...p[active], ...patch } };
      return updated;
    });
  };
  const updateTone = (k, v) => update({ tone: { ...persona.tone, [k]: v } });

  const save = async () => {
    try {
      await apiPut(`/api/v1/prompts/${active}`, persona);
      toast.success(`${persona.name}'s persona saved to backend.`);
    } catch (err) {
      toast.error(`Failed to save persona: ${err.message}`);
    }
  };

  const reset = async () => {
    if (!window.confirm(`Reset ${persona.name} to factory defaults?`)) return;
    try {
      await apiPut(`/api/v1/prompts/${active}`, DEFAULTS[active]);
      setPersonas((p) => ({ ...p, [active]: DEFAULTS[active] }));
      toast(`${persona.name} reset to defaults.`);
    } catch (err) {
      toast.error("Failed to reset persona.");
    }
  };

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(persona, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `${persona.name.toLowerCase()}_persona.json`; a.click();
    URL.revokeObjectURL(url);
    toast.success(`Exported ${persona.name}.json`);
  };

  // Live test against real LLM engine backend
  const runPreview = async () => {
    if (!previewInput.trim()) return;
    const userMsg = previewInput.trim();
    setPreviewInput("");
    setPreviewLog((l) => [...l, { who: "user", text: userMsg }]);
    setPreviewSpeaking(true);

    try {
      const data = await apiPost(`/api/v1/prompts/${active}/test`, {
        system_prompt: buildCompiledPrompt(persona),
        user_message: userMsg,
        temperature: persona.temperature,
        max_tokens: persona.maxTokens
      });
      setPreviewLog((l) => [...l, { who: "avatar", text: data.response }]);
    } catch (err) {
      toast.error(`Testing error: ${err.message}`);
      setPreviewLog((l) => [...l, { who: "avatar", text: "[Error: Live connection failed]" }]);
    } finally {
      setTimeout(() => setPreviewSpeaking(false), 1500);
    }
  };

  const tokenEstimate = useMemo(() => {
    const s = (persona.systemPrompt || "") + (persona.examples || []).map(e => e.user + e.assistant).join(" ");
    return Math.round(s.length / 4);
  }, [persona]);

  return (
    <div className="mx-auto max-w-7xl px-5 sm:px-8 py-10">
      <Header
        overline="Prompt studio"
        title="Author the soul of each agent."
        sub="Tune persona, tone, guardrails and knowledge per avatar. Changes are persisted in database; test live against Groq."
        actions={(
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={reset} className="rounded-full"><RotateCcw className="h-4 w-4 mr-1.5"/> Reset</Button>
            <Button variant="outline" onClick={exportJson} className="rounded-full"><Download className="h-4 w-4 mr-1.5"/> Export JSON</Button>
            <Button onClick={save} className="rounded-full bg-gradient-primary text-primary-foreground"><Save className="h-4 w-4 mr-1.5"/> Save persona</Button>
          </div>
        )}
      />

      {/* Avatar selector strip */}
      <div className="mt-8 paper-card p-3 flex items-center gap-2 overflow-x-auto">
        {Object.entries(AVATAR_VARIANTS).map(([k, v]) => (
          <button
            key={k}
            onClick={() => setActive(k)}
            className={"flex items-center gap-3 rounded-2xl px-4 py-2.5 border transition-all shrink-0 " +
              (active === k ? "bg-ink text-cream border-ink" : "bg-paper border-border hover:bg-muted")}>
            <div className="h-9 w-9 rounded-xl grid place-items-center" style={{ background: `linear-gradient(135deg, ${v.skin}, ${v.outfit})` }}>
              <div className="h-5 w-5 rounded-full" style={{ background: v.skin, boxShadow: `0 0 0 2px ${v.hair}` }} />
            </div>
            <div className="text-left">
              <div className="font-display text-base leading-tight">{v.name}</div>
              <div className={"text-[10px] font-mono uppercase tracking-[0.18em] " + (active === k ? "text-cream/70" : "text-muted-foreground")}>{(personas[k] || DEFAULTS[k]).role}</div>
            </div>
          </button>
        ))}
        <div className="ml-auto pr-1 hidden md:flex items-center gap-2 text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">
          <Sparkles className="h-3.5 w-3.5 text-accent"/> ~{tokenEstimate} tokens system context
        </div>
      </div>

      <div className="mt-6 grid lg:grid-cols-12 gap-5">
        {/* LEFT: Editor */}
        <div className="lg:col-span-7 space-y-5">
          <Section icon={Settings2} title="Identity" subtitle="Who is this avatar, and how do they show up?">
            <div className="grid sm:grid-cols-2 gap-4">
              <FieldShell label="Display name">
                <Input value={persona.name} onChange={(e) => update({ name: e.target.value })} className="bg-paper border-border"/>
              </FieldShell>
              <FieldShell label="Role">
                <Input value={persona.role} onChange={(e) => update({ role: e.target.value })} className="bg-paper border-border"/>
              </FieldShell>
              <FieldShell label="Primary language">
                <Select value={persona.language} onValueChange={(v) => update({ language: v })}>
                  <SelectTrigger className="bg-paper border-border"><SelectValue/></SelectTrigger>
                  <SelectContent>{LANGS.map(l => <SelectItem key={l.v} value={l.v}>{l.n}</SelectItem>)}</SelectContent>
                </Select>
              </FieldShell>
              <FieldShell label="Voice (TTS)">
                <Select value={persona.voiceId} onValueChange={(v) => update({ voiceId: v })}>
                  <SelectTrigger className="bg-paper border-border"><SelectValue/></SelectTrigger>
                  <SelectContent>{VOICES.map(l => <SelectItem key={l.v} value={l.v}>{l.n}</SelectItem>)}</SelectContent>
                </Select>
              </FieldShell>
            </div>
          </Section>

          <Section icon={Bot} title="Model & generation" subtitle="LLM backend and decoding parameters.">
            <div className="grid sm:grid-cols-2 gap-4">
              <FieldShell label="Model">
                <Select value={persona.model} onValueChange={(v) => update({ model: v })}>
                  <SelectTrigger className="bg-paper border-border"><SelectValue/></SelectTrigger>
                  <SelectContent>{MODELS.map(l => <SelectItem key={l.v} value={l.v}>{l.n}</SelectItem>)}</SelectContent>
                </Select>
              </FieldShell>
              <FieldShell label={`Max tokens · ${persona.maxTokens}`}>
                <Slider value={[persona.maxTokens]} onValueChange={(v) => update({ maxTokens: v[0] })} min={80} max={600} step={10}/>
              </FieldShell>
              <FieldShell label={`Temperature · ${persona.temperature.toFixed(2)}`}>
                <Slider value={[persona.temperature * 100]} onValueChange={(v) => update({ temperature: v[0] / 100 })} max={100} step={1}/>
                <div className="mt-1 flex justify-between text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">
                  <span>Deterministic</span><span>Creative</span>
                </div>
              </FieldShell>
              <div className="grid grid-cols-3 gap-2">
                <SwitchTile label="Human handoff" v={persona.enableHandoff} onChange={(v) => update({ enableHandoff: v })}/>
                <SwitchTile label="Post-call summary" v={persona.enableSummary} onChange={(v) => update({ enableSummary: v })}/>
                <SwitchTile label="Email follow-up" v={persona.enableEmail} onChange={(v) => update({ enableEmail: v })}/>
              </div>
            </div>
          </Section>

          <Section icon={Wand2} title="Tone matrix" subtitle="Personality dials. These rewrite phrasing in real time; they don't change facts.">
            <div className="space-y-4">
              {TONES.map(t => (
                <div key={t.key}>
                  <div className="flex items-center justify-between">
                    <Label className="text-sm">{t.label}</Label>
                    <span className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{persona.tone[t.key]}%</span>
                  </div>
                  <Slider value={[persona.tone[t.key]]} onValueChange={(v) => updateTone(t.key, v[0])} max={100} step={1}/>
                  <div className="mt-1 flex justify-between text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">
                    <span>{t.left}</span><span>{t.right}</span>
                  </div>
                </div>
              ))}
            </div>
          </Section>

          <Section icon={FileText} title="System prompt" subtitle="The constitution of this agent. Everything else is overlay.">
            <Textarea
              value={persona.systemPrompt}
              onChange={(e) => update({ systemPrompt: e.target.value })}
              rows={9}
              className="bg-paper border-border font-mono text-[12.5px] leading-relaxed"
              placeholder="You are…"
            />
            <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground">
              <span>{persona.systemPrompt.length} characters</span>
              <button onClick={() => { navigator.clipboard.writeText(persona.systemPrompt); toast("Prompt copied"); }} className="inline-flex items-center gap-1.5 hover:text-foreground">
                <Copy className="h-3.5 w-3.5"/> Copy
              </button>
            </div>
          </Section>

          <Section icon={BookOpen} title="Few-shot examples" subtitle="Two or three concrete turns are worth a thousand instructions.">
            <div className="space-y-3">
              {persona.examples.map((ex, i) => (
                <div key={i} className="rounded-xl border border-border bg-paper p-3 relative">
                  <button
                    onClick={() => update({ examples: persona.examples.filter((_, j) => j !== i) })}
                    className="absolute top-2 right-2 h-7 w-7 grid place-items-center rounded-full text-muted-foreground hover:bg-muted">
                    <Trash2 className="h-3.5 w-3.5"/>
                  </button>
                  <div className="grid gap-2">
                    <FieldShell label={`Caller turn #${i + 1}`}>
                      <Textarea rows={2} value={ex.user} onChange={(e) => {
                        const next = [...persona.examples]; next[i] = { ...next[i], user: e.target.value }; update({ examples: next });
                      }} className="bg-background border-border"/>
                    </FieldShell>
                    <FieldShell label={`${persona.name} responds`}>
                      <Textarea rows={3} value={ex.assistant} onChange={(e) => {
                        const next = [...persona.examples]; next[i] = { ...next[i], assistant: e.target.value }; update({ examples: next });
                      }} className="bg-background border-border"/>
                    </FieldShell>
                  </div>
                </div>
              ))}
              <Button variant="outline" onClick={() => update({ examples: [...persona.examples, { user: "", assistant: "" }] })} className="rounded-full">
                <Plus className="h-4 w-4 mr-1.5"/> Add example
              </Button>
            </div>
          </Section>

          <Section icon={ShieldAlert} title="Guardrails" subtitle="Hard constraints. The model is instructed to refuse or escalate when violated.">
            <div className="space-y-2">
              {persona.guardrails.map((g, i) => (
                <div key={i} className="flex items-center gap-2 rounded-xl border border-border bg-paper px-3 py-2">
                  <Input value={g} onChange={(e) => {
                    const next = [...persona.guardrails]; next[i] = e.target.value; update({ guardrails: next });
                  }} className="h-9 border-0 bg-transparent shadow-none px-0 focus-visible:ring-0"/>
                  <button onClick={() => update({ guardrails: persona.guardrails.filter((_, j) => j !== i) })} className="h-8 w-8 grid place-items-center rounded-full text-muted-foreground hover:bg-muted">
                    <Trash2 className="h-3.5 w-3.5"/>
                  </button>
                </div>
              ))}
              <Button variant="outline" onClick={() => update({ guardrails: [...persona.guardrails, ""] })} className="rounded-full">
                <Plus className="h-4 w-4 mr-1.5"/> Add guardrail
              </Button>
            </div>
          </Section>

          <Section icon={Upload} title="Knowledge sources" subtitle="Documents indexed into the per-agent vector store. Backed by pgvector in production.">
            <div className="space-y-2">
              {persona.knowledge.map((k, i) => (
                <div key={i} className="flex items-center gap-3 rounded-xl border border-border bg-paper px-3 py-2.5">
                  <div className="h-9 w-9 rounded-lg bg-accent/10 text-accent grid place-items-center"><FileText className="h-4 w-4"/></div>
                  <div className="flex-1">
                    <div className="text-sm font-medium">{k.name}</div>
                    <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{k.size} • {k.indexed ? "indexed" : "pending"}</div>
                  </div>
                  <Badge variant="outline" className={k.indexed ? "bg-success/10 text-success border-success/30" : "bg-muted text-muted-foreground"}>
                    {k.indexed ? "Ready" : "Indexing"}
                  </Badge>
                  <button onClick={() => update({ knowledge: persona.knowledge.filter((_, j) => j !== i) })} className="h-8 w-8 grid place-items-center rounded-full text-muted-foreground hover:bg-muted">
                    <Trash2 className="h-3.5 w-3.5"/>
                  </button>
                </div>
              ))}
              <Button variant="outline" onClick={() => {
                update({ knowledge: [...persona.knowledge, { name: `doc_${Date.now()}.pdf`, size: "—", indexed: false }] });
                toast("Document queued for indexing (mocked).");
              }} className="rounded-full">
                <Upload className="h-4 w-4 mr-1.5"/> Upload document
              </Button>
            </div>
          </Section>
        </div>

        {/* RIGHT: Live preview */}
        <div className="lg:col-span-5 space-y-5 lg:sticky lg:top-20 self-start">
          <div className="paper-card overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <div>
                <div className="overline">Live preview</div>
                <div className="font-display text-lg text-ink">{persona.name} • {persona.role}</div>
              </div>
              <Badge variant="outline" className="border-border bg-paper font-mono text-[10px]">{persona.model}</Badge>
            </div>
            <div className="rounded-none overflow-hidden bg-[hsl(36_55%_96%)] relative">
              <Avatar3D variant={active} speaking={previewSpeaking} height={300} showHalo showParticles={false} />
              <div className="absolute top-3 left-3 right-3 flex items-center justify-between">
                <span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink">
                  {previewSpeaking ? "Speaking" : "Idle"}
                </span>
                <span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink inline-flex items-center gap-1.5">
                  <Languages className="h-3 w-3"/> {persona.language}
                </span>
              </div>
            </div>
            <ScrollArea className="h-[220px]">
              <div className="p-4 space-y-3">
                {previewLog.map((m, i) => (
                  <div key={i} className={"flex gap-2 " + (m.who === "user" ? "flex-row-reverse" : "")}>
                    <div className={"h-7 w-7 rounded-full grid place-items-center text-xs shrink-0 " + (m.who === "avatar" ? "bg-gradient-primary text-primary-foreground" : "bg-accent/15 text-accent")}>
                      {m.who === "avatar" ? <Bot className="h-3.5 w-3.5"/> : <User className="h-3.5 w-3.5"/>}
                    </div>
                    <div className={"max-w-[78%] rounded-2xl px-3 py-2 text-sm " + (m.who === "avatar" ? "bg-paper border border-border" : "bg-ink text-cream")}>
                      {m.text}
                    </div>
                  </div>
                ))}
              </div>
            </ScrollArea>
            <div className="p-3 border-t border-border flex items-center gap-2">
              <Input
                value={previewInput}
                onChange={(e) => setPreviewInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") runPreview(); }}
                placeholder={`Test ${persona.name}…`}
                className="bg-paper border-border"
              />
              <Button onClick={runPreview} className="rounded-full bg-gradient-primary text-primary-foreground"><Play className="h-4 w-4"/></Button>
            </div>
          </div>

          {/* Compiled prompt preview */}
          <div className="paper-card p-5">
            <div className="flex items-center justify-between">
              <div>
                <div className="overline">Compiled prompt</div>
                <div className="font-display text-lg text-ink">What the model actually sees</div>
              </div>
              <button onClick={() => { navigator.clipboard.writeText(buildCompiledPrompt(persona)); toast.success("Compiled prompt copied"); }} className="text-xs inline-flex items-center gap-1.5 text-primary hover:underline">
                <Copy className="h-3.5 w-3.5"/> Copy
              </button>
            </div>
            <pre className="mt-3 max-h-[260px] overflow-auto rounded-xl bg-[hsl(215_38%_13%)] text-cream/90 p-3 text-[11.5px] leading-relaxed font-mono">
{buildCompiledPrompt(persona)}
            </pre>
          </div>

          <div className="paper-card p-5">
            <div className="overline">Promote to production</div>
            <p className="mt-2 text-sm text-muted-foreground">When you're happy, ship this persona to the live conversation page. It will be loaded by the FastAPI agent gateway.</p>
            <Button className="mt-3 w-full rounded-full bg-gradient-primary text-primary-foreground" onClick={() => { save(); toast.success(`${persona.name} promoted to production.`); }}>
              <Sparkles className="h-4 w-4 mr-1.5"/> Deploy {persona.name}
              <ChevronRight className="h-4 w-4 ml-1"/>
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Section({ icon: Icon, title, subtitle, children }) {
  return (
    <section className="paper-card p-5">
      <div className="flex items-start gap-3">
        <div className="h-10 w-10 rounded-xl bg-accent/10 text-accent grid place-items-center shrink-0"><Icon className="h-5 w-5"/></div>
        <div className="flex-1">
          <div className="font-display text-xl text-ink leading-tight">{title}</div>
          <div className="text-sm text-muted-foreground">{subtitle}</div>
        </div>
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}
function FieldShell({ label, children }) {
  return (
    <div>
      <Label className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">{label}</Label>
      <div className="mt-1.5">{children}</div>
    </div>
  );
}
function SwitchTile({ label, v, onChange }) {
  return (
    <label className="flex flex-col gap-2 rounded-xl border border-border bg-paper p-3 cursor-pointer">
      <span className="text-xs">{label}</span>
      <Switch checked={v} onCheckedChange={onChange}/>
    </label>
  );
}

function buildCompiledPrompt(p) {
  const toneDesc = describeTone(p.tone || { formality: 50, warmth: 50, brevity: 50, playful: 50, proactive: 50 });
  const guardrails = (p.guardrails || []).filter(Boolean).map((g, i) => `${i + 1}. ${g}`).join("\n");
  const examples = (p.examples || []).filter(e => e.user && e.assistant).map(e => `<example>\nuser: ${e.user}\nassistant: ${e.assistant}\n</example>`).join("\n");
  return `# SYSTEM
${p.systemPrompt || ""}

# PERSONA
- name: ${p.name || ""}
- role: ${p.role || ""}
- language: ${p.language || ""}
- voice: ${p.voiceId || ""}

# TONE
${toneDesc}

# CAPABILITIES
- handoff_to_human: ${p.enableHandoff || false}
- post_call_summary: ${p.enableSummary || false}
- email_followup:  ${p.enableEmail || false}

# GUARDRAILS (must always hold)
${guardrails || "(none)"}

# FEW-SHOT
${examples || "(none)"}

# RUNTIME
- model: ${p.model || ""}
- temperature: ${p.temperature || 0.7}
- max_tokens: ${p.maxTokens || 250}`;
}

function describeTone(t) {
  const map = [
    ["formality", t.formality > 60 ? "academic and structured" : t.formality < 40 ? "casual and conversational" : "balanced"],
    ["warmth", t.warmth > 60 ? "warm and reassuring" : t.warmth < 40 ? "neutral and matter-of-fact" : "moderately warm"],
    ["brevity", t.brevity > 60 ? "concise, ≤2 sentences per turn unless asked" : t.brevity < 40 ? "thorough and explanatory" : "balanced length"],
    ["playful", t.playful > 60 ? "lightly witty when appropriate" : "reserved and earnest"],
    ["proactive", t.proactive > 60 ? "offers next steps unprompted" : "answers only what is asked"]
  ];
  return "- " + map.map(([k, v]) => `${k}: ${v}`).join("\n- ");
}
