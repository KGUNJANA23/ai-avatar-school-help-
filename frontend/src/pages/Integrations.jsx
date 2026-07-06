import React, { useEffect, useState } from "react";
import { Header } from "@/pages/Telephony";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ArrowUpRight, Plug, Search, Sparkles, CheckCircle2, GraduationCap, MessageSquare, CreditCard, Calendar, Mail, Database, Slack, Zap } from "lucide-react";
import { Input } from "@/components/ui/input";
import { apiGet, apiPost, apiDelete } from "@/lib/api";
import { toast } from "sonner";

const CATS = ["All", "Telephony", "LLM", "Voice", "CRM & SIS", "Comms", "Payments", "Calendars"];

const PROVIDERS_STATIC = [
  { name: "Twilio",        cat: "Telephony", desc: "PSTN, SIP trunks, programmable voice and number provisioning.", status: "connected", color: "#e3553a" },
  { name: "Plivo",         cat: "Telephony", desc: "Alternative carrier with global DIDs and SMS.", status: "available", color: "#33b5b5" },
  { name: "Groq",          cat: "LLM",       desc: "LPU-accelerated inference for sub-300ms LLM responses.", status: "connected", color: "#0f6f4d" },
  { name: "OpenAI",        cat: "LLM",       desc: "Drop-in alternate LLM — GPT-4o for high-context calls.", status: "available", color: "#0c0c0c" },
  { name: "ElevenLabs",    cat: "Voice",     desc: "Studio-grade neural voices with accent control.", status: "connected", color: "#1f4cff" },
  { name: "Deepgram",      cat: "Voice",     desc: "Streaming ASR with diarization and language ID.", status: "connected", color: "#1a1a1a" },
  { name: "Salesforce",    cat: "CRM & SIS", desc: "Push transcripts and outcomes to Service Cloud cases.", status: "available", color: "#1e8bd1" },
  { name: "Workday SIS",   cat: "CRM & SIS", desc: "Read course, enrollment and registrar data.", status: "available", color: "#0e3a78" },
  { name: "Banner ERP",    cat: "CRM & SIS", desc: "Ellucian Banner connector for admissions & finance.", status: "available", color: "#3a5a78" },
  { name: "Slack",         cat: "Comms",     desc: "Live channel for escalations and approvals.", status: "connected", color: "#4a154b" },
  { name: "Gmail / Outlook", cat: "Comms",   desc: "Auto-send checklists and follow-ups to callers.", status: "available", color: "#c9302c" },
  { name: "Stripe",        cat: "Payments",  desc: "Fee payments, application charges and refunds.", status: "available", color: "#5469d4" },
  { name: "Google Calendar", cat: "Calendars", desc: "Book campus tours and counseling slots.", status: "connected", color: "#1a73e8" }
];

const ICONS = {
  Telephony: Plug, LLM: Sparkles, Voice: Zap, "CRM & SIS": Database, Comms: MessageSquare, Payments: CreditCard, Calendars: Calendar
};

export default function Integrations() {
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("All");
  const [integrationsList, setIntegrationsList] = useState([]);

  const loadIntegrations = async () => {
    try {
      const data = await apiGet("/api/v1/integrations");
      setIntegrationsList(data);
    } catch (err) {
      console.error("Failed to load integrations status:", err);
    }
  };

  useEffect(() => {
    loadIntegrations();
  }, []);

  const handleToggleConnect = async (name, currentlyConnected) => {
    try {
      if (currentlyConnected) {
        await apiDelete(`/api/v1/integrations/${name.toLowerCase()}`);
        toast.success(`Disconnected from ${name}`);
      } else {
        await apiPost(`/api/v1/integrations/${name.toLowerCase()}/connect`, {
          api_key: "gsk_dummy_integration_key_12345",
          api_secret: ""
        });
        toast.success(`Connected to ${name}`);
      }
      loadIntegrations();
    } catch (err) {
      toast.error(`Failed to configure ${name}: ${err.message}`);
    }
  };

  const providers = PROVIDERS_STATIC.map(p => {
    const nameKey = p.name.includes("Gmail") ? "gmail" : p.name.toLowerCase();
    const match = integrationsList.find(i => i.name === nameKey);
    if (match) {
      return { ...p, status: match.connected ? "connected" : "available" };
    }
    return p;
  });

  const filtered = providers.filter(p => (cat === "All" || p.cat === cat) && (p.name + p.desc).toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="mx-auto max-w-7xl px-5 sm:px-8 py-10">
      <Header overline="Universal connectivity" title="Dock Aether into your campus stack." sub="60+ ready integrations across telephony, LLMs, voice, SIS, CRM, calendars and payments — plus a typed SDK to bring your own." actions={(
        <Button className="rounded-full bg-gradient-primary text-primary-foreground"><Plug className="h-4 w-4 mr-1.5"/> Add integration</Button>
      )} />

      {/* Search & filter */}
      <div className="mt-8 flex flex-col md:flex-row md:items-center gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground"/>
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search integrations…" className="h-11 pl-9 bg-paper border-border"/>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {CATS.map(c => (
            <button key={c} onClick={() => setCat(c)} className={"text-xs px-3 py-1.5 rounded-full transition-colors " + (cat === c ? "bg-ink text-cream" : "bg-paper border border-border text-foreground hover:bg-muted")}>{c}</button>
          ))}
        </div>
      </div>

      {/* Grid */}
      <div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {filtered.map((p) => {
          const Icon = ICONS[p.cat] || Plug;
          const connected = p.status === "connected";
          return (
            <div key={p.name} className="paper-card p-5 flex flex-col group hover:-translate-y-1 transition-transform">
              <div className="flex items-start gap-3">
                <div className="h-12 w-12 rounded-2xl grid place-items-center text-white shadow-soft" style={{ background: p.color }}>
                  <Icon className="h-5 w-5"/>
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between">
                    <div className="font-display text-xl text-ink leading-tight">{p.name}</div>
                    {connected ? <Badge className="bg-success/10 text-success border-success/30" variant="outline"><CheckCircle2 className="h-3 w-3 mr-1"/> Connected</Badge>
                               : <Badge className="bg-muted text-muted-foreground border-border" variant="outline">Available</Badge>}
                  </div>
                  <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{p.cat}</div>
                </div>
              </div>
              <p className="mt-3 text-sm text-muted-foreground">{p.desc}</p>
              <div className="mt-auto pt-5 flex items-center justify-between">
                <a className="text-xs font-mono uppercase tracking-[0.18em] text-primary inline-flex items-center gap-1.5">Docs <ArrowUpRight className="h-3 w-3"/></a>
                <Button size="sm" onClick={() => handleToggleConnect(p.name, connected)} variant={connected ? "outline" : "default"} className={connected ? "rounded-full" : "rounded-full bg-gradient-primary text-primary-foreground"}>
                  {connected ? "Disconnect" : "Connect"}
                </Button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Featured handoff section */}
      <div className="mt-12 grid lg:grid-cols-3 gap-5">
        {[
          { Icon: GraduationCap, t: "SIS deep-sync", d: "Two-way sync with Banner, Workday and Anthology for live student records." },
          { Icon: Mail,          t: "Smart follow-ups", d: "Auto-draft contextual emails post-call — student approves with one click." },
          { Icon: Slack,         t: "Live escalations", d: "Negative sentiment? Aether pings the right Slack channel with full context." }
        ].map((f, i) => (
          <div key={i} className="paper-card p-6 relative overflow-hidden">
            <f.Icon className="h-7 w-7 text-primary"/>
            <div className="mt-3 font-display text-2xl text-ink">{f.t}</div>
            <p className="mt-2 text-sm text-muted-foreground">{f.d}</p>
            <a className="mt-5 inline-flex items-center gap-2 text-sm font-medium text-primary hover:underline">Set up <ArrowUpRight className="h-4 w-4"/></a>
          </div>
        ))}
      </div>
    </div>
  );
}
