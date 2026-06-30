import React, { useState } from "react";
import { Header } from "@/pages/Telephony";
import { Copy, KeyRound, Terminal, ArrowUpRight, ShieldCheck, BookOpen, Webhook, ChevronRight, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { toast } from "sonner";

const ENDPOINTS = [
  { method: "POST", path: "/v1/sessions", desc: "Create a new voice session with an avatar." },
  { method: "GET",  path: "/v1/sessions/{id}", desc: "Fetch session metadata and transcript." },
  { method: "POST", path: "/v1/dial", desc: "Outbound dial to PSTN, attach an avatar agent." },
  { method: "POST", path: "/v1/agents", desc: "Register or update an avatar persona." },
  { method: "POST", path: "/v1/webhooks", desc: "Subscribe to lifecycle events (call.started, call.ended…)" },
  { method: "GET",  path: "/v1/analytics", desc: "Query aggregated KPIs by intent, language, agent." }
];

const CODE = {
  js: `// initialise the Aether voice agent
import { Aether } from "@aether/sdk";

const client = new Aether({ apiKey: process.env.AETHER_KEY });

const session = await client.sessions.create({
  agent: "aria-en",        // "kai", "maya", "iris"
  language: "en-US",
  dial: "+14152221111",
  callbacks: {
    onTranscript: (line) => console.log(line),
    onIntent: (intent) => console.log(intent)
  }
});

console.log("→ session", session.id);
`,
  py: `# pip install aether-voice
from aether import Aether

client = Aether(api_key=os.environ["AETHER_KEY"])

session = client.sessions.create(
    agent="aria-en",
    language="en-US",
    dial="+14152221111"
)
print("→ session", session.id)
`,
  curl: `curl -X POST https://api.aether.ai/v1/sessions \\
  -H "Authorization: Bearer $AETHER_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"agent":"aria-en","language":"en-US","dial":"+14152221111"}'
`
};

export default function ApiDocs() {
  const [tab, setTab] = useState("js");
  const copy = (k) => { navigator.clipboard.writeText(CODE[k]); toast.success("Code copied to clipboard"); };
  return (
    <div className="mx-auto max-w-7xl px-5 sm:px-8 py-10">
      <Header overline="API & SDK" title="The Aether Codex." sub="REST + WebSocket APIs to compose voice agents into your registrar, CRM and helpdesk." actions={(
        <div className="flex items-center gap-2">
          <Button variant="outline" className="rounded-full"><KeyRound className="h-4 w-4 mr-1.5"/> Request key</Button>
          <Button className="rounded-full bg-gradient-primary text-primary-foreground"><BookOpen className="h-4 w-4 mr-1.5"/> Documentation</Button>
        </div>
      )} />

      <div className="mt-10 grid lg:grid-cols-12 gap-5">
        {/* Quickstart code */}
        <div className="lg:col-span-8">
          <div className="glass-ink rounded-2xl overflow-hidden">
            <div className="flex items-center justify-between px-5 py-3 border-b border-white/10">
              <div className="flex items-center gap-2">
                <Terminal className="h-4 w-4 text-accent"/>
                <div className="font-mono text-xs uppercase tracking-[0.2em] text-cream/80">aether_engine_v1.0</div>
              </div>
              <Tabs value={tab} onValueChange={setTab}>
                <TabsList className="bg-white/5 border border-white/10">
                  <TabsTrigger value="js" className="data-[state=active]:bg-accent data-[state=active]:text-accent-foreground text-cream">JS</TabsTrigger>
                  <TabsTrigger value="py" className="data-[state=active]:bg-accent data-[state=active]:text-accent-foreground text-cream">Python</TabsTrigger>
                  <TabsTrigger value="curl" className="data-[state=active]:bg-accent data-[state=active]:text-accent-foreground text-cream">cURL</TabsTrigger>
                </TabsList>
              </Tabs>
            </div>
            <div className="relative">
              <button onClick={() => copy(tab)} className="absolute top-3 right-3 inline-flex items-center gap-1.5 text-[10px] font-mono uppercase tracking-[0.18em] text-cream/80 bg-white/10 hover:bg-white/15 rounded-full px-2.5 py-1">
                <Copy className="h-3 w-3"/> Copy
              </button>
              <pre className="p-5 text-[12.5px] leading-relaxed font-mono text-cream/90 overflow-auto"><code>{CODE[tab]}</code></pre>
            </div>
          </div>

          {/* Endpoints */}
          <div className="mt-6 paper-card overflow-hidden">
            <div className="px-5 py-4 border-b border-border">
              <div className="overline">REST endpoints</div>
              <div className="font-display text-2xl text-ink">Core surface</div>
            </div>
            <ul className="divide-y divide-border">
              {ENDPOINTS.map(e => (
                <li key={e.path} className="flex items-center gap-3 px-5 py-4 hover:bg-muted/40">
                  <Badge className={"font-mono " + (e.method === "GET" ? "bg-primary/10 text-primary border-primary/30" : "bg-accent/10 text-accent border-accent/30")} variant="outline">{e.method}</Badge>
                  <code className="font-mono text-sm text-ink">{e.path}</code>
                  <div className="text-sm text-muted-foreground ml-2 hidden md:block">{e.desc}</div>
                  <ChevronRight className="h-4 w-4 text-muted-foreground ml-auto"/>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Side panel */}
        <div className="lg:col-span-4 space-y-5">
          <div className="paper-card p-5">
            <div className="overline">Core principles</div>
            <ul className="mt-3 space-y-3 text-sm">
              {[
                { Icon: ShieldCheck, t: "AES-256 encryption at rest, TLS 1.3 in transit." },
                { Icon: Webhook,    t: "Idempotent webhooks with HMAC signatures." },
                { Icon: BookOpen,   t: "OpenAPI 3.1 spec, generated SDKs for 6 languages." },
                { Icon: Sparkles,   t: "Bring-your-own LLM — Groq, OpenAI, Mistral, Azure." }
              ].map((p, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="h-8 w-8 rounded-lg grid place-items-center bg-accent/10 text-accent"><p.Icon className="h-4 w-4"/></span>
                  <span>{p.t}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="paper-card p-5">
            <div className="overline">Webhook events</div>
            <div className="mt-2 font-display text-lg text-ink">Subscribe to lifecycle</div>
            <div className="mt-3 space-y-2">
              {["call.started","call.transcript.partial","call.transcript.final","call.intent.detected","call.handoff.requested","call.ended"].map(e => (
                <div key={e} className="flex items-center justify-between rounded-lg border border-border bg-paper px-3 py-2">
                  <code className="font-mono text-xs text-ink">{e}</code>
                  <button className="text-[10px] font-mono uppercase tracking-[0.18em] text-primary inline-flex items-center gap-1">Subscribe <ArrowUpRight className="h-3 w-3"/></button>
                </div>
              ))}
            </div>
          </div>
          <div className="paper-card p-5">
            <div className="overline">Need a guide?</div>
            <p className="mt-2 text-sm text-muted-foreground">Senior architects run free 30-min reviews of your campus stack and recommend the cleanest integration path.</p>
            <Button className="mt-3 w-full rounded-full bg-gradient-primary text-primary-foreground">Schedule a review</Button>
          </div>
        </div>
      </div>
    </div>
  );
}
