import React, { useEffect, useState } from "react";
import { Activity, MessagesSquare, Phone, Smile, Frown, Meh, Filter, Download, ArrowUpRight } from "lucide-react";
import { Header } from "@/pages/Telephony";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { LineChart, Line, AreaChart, Area, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, PieChart, Pie, Cell } from "recharts";
import { apiGet } from "@/lib/api";
import { cn } from "@/lib/utils";

const SERIES = Array.from({ length: 14 }).map((_, i) => ({
  day: `D${i+1}`,
  calls: 320 + Math.round(Math.sin(i * 0.7) * 80 + Math.random() * 60),
  resolved: 240 + Math.round(Math.sin(i * 0.6 + 1) * 70 + Math.random() * 40),
  sentiment: 60 + Math.round(Math.sin(i * 0.4) * 20 + Math.random() * 8)
}));

const LANG = [
  { name: "English", v: 56 }, { name: "Hindi", v: 18 },
  { name: "Spanish", v: 9 }, { name: "Mandarin", v: 7 },
  { name: "Other", v: 10 }
];
const LANG_COLORS = ["hsl(182 64% 36%)", "hsl(26 86% 56%)", "hsl(146 35% 45%)", "hsl(215 60% 40%)", "hsl(35 30% 70%)"];

const INTENTS = [
  { i: "Admissions", v: 42 },
  { i: "Helpdesk", v: 28 },
  { i: "Financial Aid", v: 16 },
  { i: "Alumni", v: 8 },
  { i: "Other", v: 6 }
];

const CALLS = [
  { id: "#AX-9002", caller: "Priya S.", intent: "Admission timeline", lang: "hi-IN", sentiment: "positive", dur: "4m 12s" },
  { id: "#AX-9003", caller: "Carlos R.", intent: "Financial aid eligibility", lang: "es-ES", sentiment: "neutral", dur: "6m 41s" },
  { id: "#AX-9004", caller: "Wei L.",    intent: "Hostel allocation", lang: "zh-CN", sentiment: "positive", dur: "3m 02s" },
  { id: "#AX-9005", caller: "Aisha B.",  intent: "Document checklist", lang: "en-US", sentiment: "frustrated", dur: "8m 19s" },
  { id: "#AX-9006", caller: "Liam K.",   intent: "Course transfer", lang: "en-US", sentiment: "positive", dur: "5m 50s" }
];

export default function Analytics() {
  const [kpis, setKpis] = useState({
    calls_count: "12,418",
    calls_delta: "+9.1%",
    avg_latency: "340ms",
    avg_latency_delta: "-12ms",
    positive_sentiment: "88.2%",
    positive_sentiment_delta: "+4.2%",
    deflection_rate: "71.4%",
    deflection_rate_delta: "+2.1%"
  });
  const [volume, setVolume] = useState(SERIES);
  const [calls, setCalls] = useState(CALLS);

  useEffect(() => {
    const loadAnalytics = async () => {
      try {
        const kpisData = await apiGet("/api/v1/analytics/kpis");
        const volumeData = await apiGet("/api/v1/analytics/volume");
        const callsData = await apiGet("/api/v1/analytics/calls");
        setKpis(kpisData);
        setVolume(volumeData);
        setCalls(callsData);
      } catch (err) {
        console.error("Failed to load analytics:", err);
      }
    };
    loadAnalytics();
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-5 sm:px-8 py-10">
      <Header overline="Lexicon & analytics" title="The pulse of every conversation." sub="Sentiment, deflection and outcomes — distilled per call, language and avatar." actions={(
        <div className="flex items-center gap-2">
          <Button variant="outline" className="rounded-full"><Filter className="h-4 w-4 mr-1.5"/> Filters</Button>
          <Button className="rounded-full bg-gradient-primary text-primary-foreground"><Download className="h-4 w-4 mr-1.5"/> Export CSV</Button>
        </div>
      )} />

      <div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Stat icon={Phone} label="Calls (7d)" value={kpis.calls_count} delta={kpis.calls_delta} tone="primary" />
        <Stat icon={Activity} label="Avg latency" value={kpis.avg_latency} delta={kpis.avg_latency_delta} tone="success" />
        <Stat icon={Smile} label="Positive sentiment" value={kpis.positive_sentiment} delta={kpis.positive_sentiment_delta} tone="success" />
        <Stat icon={MessagesSquare} label="Deflection" value={kpis.deflection_rate} delta={kpis.deflection_rate_delta} tone="primary" />
      </div>

      <div className="mt-8 grid lg:grid-cols-12 gap-5">
        {/* Calls vs Resolved */}
        <div className="lg:col-span-8 paper-card p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="overline">Volume • 14 days</div>
              <div className="font-display text-xl text-ink">Calls vs resolutions</div>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">
              <Legend color="hsl(182 64% 36%)" label="Calls"/>
              <Legend color="hsl(26 86% 56%)" label="Resolved"/>
            </div>
          </div>
          <div className="h-[280px] mt-4">
            <ResponsiveContainer>
              <AreaChart data={volume} margin={{ left: 0, right: 10, top: 10, bottom: 0 }}>
                <defs>
                  <linearGradient id="gC" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="hsl(182 64% 36%)" stopOpacity={0.5}/><stop offset="100%" stopColor="hsl(182 64% 36%)" stopOpacity={0}/></linearGradient>
                  <linearGradient id="gR" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="hsl(26 86% 56%)" stopOpacity={0.5}/><stop offset="100%" stopColor="hsl(26 86% 56%)" stopOpacity={0}/></linearGradient>
                </defs>
                <CartesianGrid stroke="hsl(var(--border))" strokeDasharray="3 6" vertical={false}/>
                <XAxis dataKey="day" tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <YAxis tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <Tooltip contentStyle={{ background: "hsl(var(--paper))", border: "1px solid hsl(var(--border))", borderRadius: 12, fontFamily: "Manrope" }}/>
                <Area type="monotone" dataKey="calls" stroke="hsl(182 64% 36%)" fill="url(#gC)" strokeWidth={2}/>
                <Area type="monotone" dataKey="resolved" stroke="hsl(26 86% 56%)" fill="url(#gR)" strokeWidth={2}/>
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
        {/* Language donut */}
        <div className="lg:col-span-4 paper-card p-5">
          <div className="overline">Language mix</div>
          <div className="font-display text-xl text-ink">By volume</div>
          <div className="h-[230px] mt-2">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={LANG} dataKey="v" nameKey="name" innerRadius={55} outerRadius={88} paddingAngle={3}>
                  {LANG.map((_, i) => <Cell key={i} fill={LANG_COLORS[i]} stroke="hsl(var(--paper))" strokeWidth={2}/>)}
                </Pie>
                <Tooltip contentStyle={{ background: "hsl(var(--paper))", border: "1px solid hsl(var(--border))", borderRadius: 12 }}/>
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {LANG.map((l, i) => (
              <div key={l.name} className="flex items-center gap-2 text-xs">
                <span className="h-2.5 w-2.5 rounded-sm" style={{ background: LANG_COLORS[i] }}/>
                <span>{l.name}</span><span className="text-muted-foreground ml-auto font-mono">{l.v}%</span>
              </div>
            ))}
          </div>
        </div>

        {/* Sentiment */}
        <div className="lg:col-span-6 paper-card p-5">
          <div className="flex items-center justify-between">
            <div>
              <div className="overline">Sentiment drift</div>
              <div className="font-display text-xl text-ink">Caller mood, hourly</div>
            </div>
            <Badge variant="outline" className="border-success/40 text-success bg-success/10">+4.2%</Badge>
          </div>
          <div className="h-[220px] mt-3">
            <ResponsiveContainer>
              <LineChart data={volume}>
                <CartesianGrid stroke="hsl(var(--border))" strokeDasharray="3 6" vertical={false}/>
                <XAxis dataKey="day" tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <YAxis tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <Tooltip contentStyle={{ background: "hsl(var(--paper))", border: "1px solid hsl(var(--border))", borderRadius: 12 }}/>
                <Line type="monotone" dataKey="sentiment" stroke="hsl(146 35% 38%)" strokeWidth={2.5} dot={{ r: 3, fill: "hsl(146 35% 38%)" }}/>
              </LineChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-xs">
            <Mood icon={Smile} label="Positive" v="68%" tone="text-success"/>
            <Mood icon={Meh} label="Neutral" v="24%" tone="text-muted-foreground"/>
            <Mood icon={Frown} label="Negative" v="8%" tone="text-destructive"/>
          </div>
        </div>

        {/* Intent bars */}
        <div className="lg:col-span-6 paper-card p-5">
          <div className="overline">Intent distribution</div>
          <div className="font-display text-xl text-ink">Where students are calling from</div>
          <div className="h-[220px] mt-3">
            <ResponsiveContainer>
              <BarChart data={INTENTS}>
                <CartesianGrid stroke="hsl(var(--border))" strokeDasharray="3 6" vertical={false}/>
                <XAxis dataKey="i" tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <YAxis tick={{ fontFamily: "JetBrains Mono", fontSize: 11, fill: "hsl(var(--muted-foreground))"}} axisLine={false} tickLine={false}/>
                <Tooltip contentStyle={{ background: "hsl(var(--paper))", border: "1px solid hsl(var(--border))", borderRadius: 12 }}/>
                <Bar dataKey="v" radius={[8, 8, 0, 0]} fill="hsl(26 86% 56%)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent calls */}
      <div className="mt-8 paper-card overflow-hidden">
        <div className="flex items-center justify-between p-5 border-b border-border">
          <div>
            <div className="overline">Recent transcripts</div>
            <div className="font-display text-2xl text-ink">582 records recovered</div>
          </div>
          <Button variant="outline" className="rounded-full">View all <ArrowUpRight className="h-4 w-4 ml-1"/></Button>
        </div>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Call ID</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Caller</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Intent</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Lang</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Sentiment</TableHead>
              <TableHead className="font-mono text-xs uppercase tracking-[0.18em]">Duration</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {calls.map(c => (
              <TableRow key={c.id}>
                <TableCell className="font-mono text-sm">{c.id}</TableCell>
                <TableCell>{c.caller}</TableCell>
                <TableCell>{c.intent}</TableCell>
                <TableCell><Badge variant="outline" className="font-mono text-[10px]">{c.lang}</Badge></TableCell>
                <TableCell>
                  <span className={"text-xs font-mono uppercase tracking-[0.18em] " + (c.sentiment === "positive" ? "text-success" : c.sentiment === "neutral" ? "text-muted-foreground" : "text-destructive")}>{c.sentiment}</span>
                </TableCell>
                <TableCell className="font-mono">{c.dur}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

function Stat({ icon: Icon, label, value, delta, tone }) {
  const map = { success: "text-success bg-success/10", primary: "text-primary bg-primary/10" };
  return (
    <div className="paper-card p-5">
      <div className="flex items-center justify-between">
        <div className={"h-9 w-9 rounded-xl grid place-items-center " + (map[tone] || "text-foreground bg-muted")}><Icon className="h-4 w-4"/></div>
        <span className={cn("text-xs font-mono font-semibold px-2 py-0.5 rounded-full", delta.startsWith("-") ? "text-destructive bg-destructive/10" : "text-success bg-success/10")}>{delta}</span>
      </div>
      <div className="mt-4 text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">{label}</div>
      <div className="font-display text-3xl text-ink mt-1">{value}</div>
    </div>
  );
}

function Legend({ color, label }) {
  return (
    <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: color }}/>{label}</span>
  );
}

function Mood({ icon: Icon, label, v, tone }) {
  return (
    <div className="flex items-center justify-between p-2.5 rounded-xl border border-border bg-paper/50">
      <span className="flex items-center gap-2"><Icon className={cn("h-4 w-4", tone)}/>{label}</span>
      <span className="font-mono font-semibold text-ink">{v}</span>
    </div>
  );
}
