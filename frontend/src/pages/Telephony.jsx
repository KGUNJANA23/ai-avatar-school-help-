import React, { useEffect, useState } from "react";
import { Phone, Hash, Globe2, Activity, ShieldCheck, Cable, Sparkles, ArrowUpRight, Server, Waves } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { apiGet, apiPost, apiPut } from "@/lib/api";
import { toast } from "sonner";

const NODES_DEFAULT = [
  { id: "sip-01", region: "US-West", load: 62, latency: 22, state: "stable" },
  { id: "sip-02", region: "EU-Central", load: 78, latency: 31, state: "stable" },
  { id: "sip-03", region: "AP-South", load: 41, latency: 38, state: "warming" },
  { id: "sip-04", region: "AP-Southeast", load: 23, latency: 27, state: "stable" }
];

const TRUNKS = [
  { id: "#882-LYC", origin: "+1 415 222 1111", target: "Aria-Admissions", calls: 142, sla: 99.92 },
  { id: "#412-AEG", origin: "+44 207 555 0101", target: "Kai-Helpdesk",   calls: 78,  sla: 99.81 },
  { id: "#009-ATH", origin: "+91 80 4123 9090", target: "Maya-Finaid",    calls: 311, sla: 99.94 },
  { id: "#127-NOV", origin: "+65 6720 4422",    target: "Iris-Alumni",    calls: 56,  sla: 99.88 }
];

export default function Telephony() {
  const [active, setActive] = useState(true);
  const [gain, setGain] = useState([72]);
  const [bargein, setBargein] = useState(true);
  
  const [statusInfo, setStatusInfo] = useState({
    connected: true,
    phone_number: "+1 (617) 555-8821",
    sid: "PN8c7a6e1234bc5678def90abcdef12345",
    carrier: "Twilio Voice",
    country: "US"
  });
  const [nodes, setNodes] = useState(NODES_DEFAULT);

  useEffect(() => {
    const loadTelephony = async () => {
      try {
        const statusData = await apiGet("/api/v1/telephony/status");
        const nodesData = await apiGet("/api/v1/telephony/nodes");
        setStatusInfo(statusData);
        if (nodesData && nodesData.length > 0) {
          const mapped = nodesData.map((node, i) => ({
            id: node.id || `sip-0${i+1}`,
            region: node.name || "Unknown Region",
            load: node.status === "active" ? 68 : 25,
            latency: parseInt(node.latency) || 45,
            state: node.status === "active" ? "stable" : "standby"
          }));
          setNodes(mapped);
        }
      } catch (err) {
        console.error("Failed to load telephony data:", err);
      }
    };
    loadTelephony();
  }, []);

  const handleProvision = async () => {
    try {
      const payload = { area_code: "212", country_code: "US" };
      const updated = await apiPost("/api/v1/telephony/provision", payload);
      setStatusInfo(updated);
      toast.success(`Successfully provisioned ${updated.phone_number}`);
    } catch (err) {
      toast.error("Failed to provision phone number.");
    }
  };

  const handleSettingsUpdate = async (activeVal, gainVal, bargeinVal) => {
    try {
      await apiPut("/api/v1/telephony/settings", {
        inbound_url: "http://localhost:8000/api/v1/telephony/inbound",
        outbound_url: "http://localhost:8000/api/v1/telephony/outbound",
        recording_enabled: bargeinVal
      });
    } catch (_) {}
  };

  const onActiveChange = (v) => {
    setActive(v);
    handleSettingsUpdate(v, gain[0], bargein);
  };

  const onGainChange = (v) => {
    setGain(v);
    handleSettingsUpdate(active, v[0], bargein);
  };

  const onBargeinChange = (v) => {
    setBargein(v);
    handleSettingsUpdate(active, gain[0], v);
  };

  return (
    <div className="mx-auto max-w-7xl px-5 sm:px-8 py-10">
      <Header overline="Telephony engine" title="Aetheric carrier mesh" sub="Configure SIP trunks, DID numbers, codecs and routing. Every dial tone, calibrated." actions={(
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="border-border bg-paper"><Activity className="h-3 w-3 mr-1 text-success"/> 14ms RTT</Badge>
          <Button onClick={handleProvision} className="rounded-full bg-gradient-primary text-primary-foreground"><Sparkles className="h-4 w-4 mr-1.5"/> Provision DID</Button>
        </div>
      )} />

      {/* Top stats */}
      <div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Stat icon={Phone} label="Active calls" value="1,482" delta="All stable" tone="success" />
        <Stat icon={Globe2} label="Connected DIDs" value="94" delta="+3 today" tone="primary" />
        <Stat icon={Cable} label="SIP trunks" value="12" delta="All stable" tone="sage" />
        <Stat icon={ShieldCheck} label="SLA (30d)" value="99.94%" delta="+0.02" tone="primary" />
      </div>

      <div className="mt-10 grid lg:grid-cols-12 gap-5">
        {/* Node mesh visualization */}
        <div className="lg:col-span-7 paper-card p-6">
          <div className="flex items-center justify-between">
            <div>
              <div className="overline">Node mesh • real-time</div>
              <div className="font-display text-2xl text-ink">Regional load distribution</div>
            </div>
            <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">42 nodes • nominal</div>
          </div>
          {/* SVG mesh */}
          <div className="mt-6 relative h-[300px]">
            <svg viewBox="0 0 800 300" className="absolute inset-0 w-full h-full">
              <defs>
                <linearGradient id="linkGrad" x1="0" x2="1">
                  <stop offset="0" stopColor="hsl(182 64% 36%)" stopOpacity="0.6"/>
                  <stop offset="1" stopColor="hsl(26 86% 56%)" stopOpacity="0.6"/>
                </linearGradient>
              </defs>
              {/* connections */}
              {[
                [100,80,400,150],[400,150,700,90],[100,80,400,250],[400,250,700,220],[400,150,400,250]
              ].map((p,i)=>(
                <path key={i} d={`M ${p[0]} ${p[1]} Q ${(p[0]+p[2])/2} ${(p[1]+p[3])/2 - 40} ${p[2]} ${p[3]}`} stroke="url(#linkGrad)" strokeWidth="1.6" fill="none" strokeDasharray="4 6">
                  <animate attributeName="stroke-dashoffset" from="0" to="-20" dur={`${2+i*0.4}s`} repeatCount="indefinite"/>
                </path>
              ))}
            </svg>
            {nodes.map((n, i) => {
              const xs = ["10%", "45%", "82%", "45%"];
              const ys = ["24%", "48%", "28%", "78%"];
              return (
                <div key={n.id} className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: xs[i] || "10%", top: ys[i] || "24%" }}>
                  <div className="relative group">
                    <div className="h-14 w-14 rounded-2xl bg-paper border border-border shadow-soft grid place-items-center">
                      <Server className="h-5 w-5 text-primary"/>
                    </div>
                    <span className="absolute -top-2 -right-2 h-3 w-3 rounded-full bg-success animate-pulse"/>
                    <div className="absolute top-full left-1/2 -translate-x-1/2 mt-2 whitespace-nowrap">
                      <div className="px-2 py-1 rounded-md bg-ink text-cream text-[10px] font-mono">{n.region} • {n.load}%</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          <div className="mt-6 grid grid-cols-4 gap-3">
            {nodes.map(n => (
              <div key={n.id} className="rounded-xl bg-paper border border-border p-3">
                <div className="flex items-center justify-between">
                  <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">{n.id}</div>
                  <span className={"text-[10px] font-mono uppercase tracking-[0.18em] " + (n.state === "stable" ? "text-success" : "text-warning")}>{n.state}</span>
                </div>
                <div className="mt-2 font-display text-lg text-ink">{n.region}</div>
                <div className="mt-2 h-1.5 rounded-full bg-muted overflow-hidden">
                  <div className="h-full bg-gradient-accent" style={{ width: n.load + "%" }} />
                </div>
                <div className="mt-1 flex items-center justify-between text-[10px] font-mono text-muted-foreground">
                  <span>load {n.load}%</span><span>{n.latency}ms</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Calibration */}
        <div className="lg:col-span-5 paper-card p-6">
          <div className="overline">Calibration</div>
          <div className="mt-2 font-display text-2xl text-ink">Voice & call dynamics</div>
          <p className="mt-1 text-sm text-muted-foreground">Tune the carrier-side behavior of the avatar layer.</p>
          <div className="mt-6 space-y-5">
            <Param icon={Waves} label="Input gain" value={`${gain[0]}%`}>
              <Slider value={gain} onValueChange={onGainChange} max={100} step={1}/>
            </Param>
            <Param icon={Sparkles} label="Barge-in" value={bargein ? "on" : "off"}>
              <div className="flex items-center justify-between">
                <span className="text-xs text-muted-foreground">Allow callers to interrupt the avatar</span>
                <Switch checked={bargein} onCheckedChange={onBargeinChange}/>
              </div>
            </Param>
            <Param icon={ShieldCheck} label="DTMF passthrough" value="enabled">
              <div className="flex items-center justify-between">
                <span className="text-xs text-muted-foreground">Forward keypad tones to backend menus</span>
                <Switch defaultChecked/>
              </div>
            </Param>
            <Param icon={Activity} label="Adaptive codec" value="Opus → μ-law">
              <div className="flex items-center gap-2">
                {["Opus 48k","μ-law 8k","G.722","AMR"].map(c => (
                  <span key={c} className={"text-[11px] px-2 py-1 rounded-full font-mono " + (c.startsWith("Opus") || c.startsWith("μ-law") ? "bg-primary/10 text-primary border border-primary/30" : "bg-paper border border-border text-muted-foreground")}>{c}</span>
                ))}
              </div>
            </Param>
            <div className="flex items-center justify-between rounded-xl border border-border bg-paper p-3">
              <div>
                <div className="text-sm font-medium">Engine status ({statusInfo.carrier})</div>
                <div className="text-xs text-muted-foreground">{active ? `Routing inbound calls to ${statusInfo.phone_number}` : "Paused"}</div>
              </div>
              <Switch checked={active} onCheckedChange={onActiveChange}/>
            </div>
          </div>
        </div>
      </div>

      {/* Active trunks */}
      <div className="mt-10 paper-card overflow-hidden">
        <div className="flex items-center justify-between p-5 border-b border-border">
          <div>
            <div className="overline">Active transmissions</div>
            <div className="font-display text-2xl text-ink">Inbound trunks & DIDs</div>
          </div>
          <Button variant="outline" className="rounded-full"><Hash className="h-4 w-4 mr-1.5"/> New DID</Button>
        </div>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Node</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Origin</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Target</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Calls 1h</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">SLA</TableHead>
              <TableHead className="text-right"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {TRUNKS.map(t => (
              <TableRow key={t.id}>
                <TableCell className="font-mono text-sm">{t.id}</TableCell>
                <TableCell>{t.origin}</TableCell>
                <TableCell><Badge className="bg-primary/10 text-primary border-primary/30" variant="outline">{t.target}</Badge></TableCell>
                <TableCell className="font-mono">{t.calls}</TableCell>
                <TableCell><span className={"text-sm font-mono " + (t.sla > 99.9 ? "text-success" : "text-warning")}>{t.sla}%</span></TableCell>
                <TableCell className="text-right"><Button size="sm" variant="ghost">Configure <ArrowUpRight className="h-4 w-4 ml-1"/></Button></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

export function Header({ overline, title, sub, actions }) {
  return (
    <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
      <div>
        <div className="overline">{overline}</div>
        <h1 className="mt-2 font-display text-4xl sm:text-5xl text-ink leading-tight">{title}</h1>
        {sub && <p className="mt-2 text-muted-foreground max-w-2xl">{sub}</p>}
      </div>
      <div>{actions}</div>
    </div>
  );
}

function Stat({ icon: Icon, label, value, delta, tone }) {
  const map = { success: "text-success bg-success/10", primary: "text-primary bg-primary/10", sage: "text-sage bg-sage/10" };
  return (
    <div className="paper-card p-5">
      <div className="flex items-center justify-between">
        <div className={"h-9 w-9 rounded-xl grid place-items-center " + (map[tone] || "text-foreground bg-muted")}><Icon className="h-4 w-4"/></div>
        <span className="text-xs font-mono text-muted-foreground">{delta}</span>
      </div>
      <div className="mt-3 font-display text-3xl text-ink">{value}</div>
      <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">{label}</div>
    </div>
  );
}

function Param({ icon: Icon, label, value, children }) {
  return (
    <div className="rounded-xl border border-border bg-paper p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="inline-flex items-center gap-2">
          <Icon className="h-4 w-4 text-primary"/>
          <span className="text-sm font-medium">{label}</span>
        </div>
        <span className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{value}</span>
      </div>
      {children}
    </div>
  );
}
