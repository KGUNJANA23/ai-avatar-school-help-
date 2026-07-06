import React, { useEffect, useRef, useState } from "react";
import Avatar3D, { AVATAR_VARIANTS } from "@/components/Avatar3D";
import { Mic, MicOff, Phone, PhoneOff, Languages, Volume2, Activity, ChevronRight, Sparkles, Bot, User, Settings2, Pause, Play, Captions } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import { getUser } from "@/lib/api";

const LANGS = [
  { v: "en-US", n: "English (US)" },
  { v: "hi-IN", n: "हिन्दी" },
  { v: "bn-IN", n: "বাংলা" },
  { v: "es-ES", n: "Español" },
  { v: "fr-FR", n: "Français" },
  { v: "zh-CN", n: "中文" },
  { v: "ja-JP", n: "日本語" },
  { v: "ar-SA", n: "العربية" }
];

export default function Conversation() {
  const [variant, setVariant] = useState("aria");
  const [lang, setLang] = useState("en-US");
  const [muted, setMuted] = useState(false);
  const [onCall, setOnCall] = useState(true);
  const [pushTalk, setPushTalk] = useState(false);
  const [captions, setCaptions] = useState(true);
  const [volume, setVolume] = useState([72]);
  const [transcript, setTranscript] = useState([]);
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [callSecs, setCallSecs] = useState(0);
  const [latency] = useState(210);
  
  // Custom Live AI states
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const idxRef = useRef(0);
  const scrollRef = useRef(null);
  const recognitionRef = useRef(null);

  const sessionId = "20260000-0000-4000-8000-000000008821";
  const backendUrl = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";

  // Load chat history from backend on mount
  useEffect(() => {
    const loadHistory = async () => {
      try {
        const res = await fetch(`${backendUrl}/api/v1/chat/messages/${sessionId}`);
        if (res.ok) {
          const data = await res.json();
          if (data && data.length > 0) {
            const formatted = data.map(m => {
              const date = new Date(m.created_at);
              const stamp = date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
              return {
                id: m.id,
                who: m.sender,
                text: m.message,
                t: stamp
              };
            });
            setTranscript(formatted);
            idxRef.current = formatted.length;
          }
        }
      } catch (err) {
        console.error("Failed to load chat history from Supabase:", err);
      }
    };
    loadHistory();
  }, [backendUrl]);

  // Synchronize Avatar speaking animation state with native browser SpeechSynthesis
  useEffect(() => {
    const checkSpeaking = setInterval(() => {
      if (window.speechSynthesis) {
        setSpeaking(window.speechSynthesis.speaking && !muted);
      }
    }, 100);
    return () => clearInterval(checkSpeaking);
  }, [muted]);

  // Helper to save message to backend
  const saveMessage = async (who, text) => {
    try {
      await fetch(`${backendUrl}/api/v1/chat/messages`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          session_id: sessionId,
          sender: who,
          message: text
        })
      });
    } catch (err) {
      console.error("Failed to save message to Supabase:", err);
    }
  };

  // Speech Recognition setup (STT)
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const rec = new SpeechRecognition();
      rec.continuous = !pushTalk;
      rec.interimResults = false;
      rec.lang = lang;

      rec.onresult = (event) => {
        const resultIndex = event.resultIndex;
        const transcriptText = event.results[resultIndex][0].transcript;
        if (transcriptText.trim()) {
          handleSendMessageInternal(transcriptText.trim());
        }
      };

      rec.onerror = (e) => {
        console.error("STT voice recognition error:", e);
      };

      rec.onend = () => {
        if (listening && !pushTalk) {
          try { rec.start(); } catch (_) {}
        }
      };

      recognitionRef.current = rec;
    }
  }, [lang, pushTalk, listening]);

  // Toggle speech recognition listener
  useEffect(() => {
    if (!recognitionRef.current) return;
    if (listening) {
      try { 
        window.speechSynthesis.cancel(); // Stop active playback on new input
        recognitionRef.current.start(); 
      } catch (_) {}
    } else {
      try { recognitionRef.current.stop(); } catch (_) {}
    }
  }, [listening]);

  const handleSendMessageInternal = async (text) => {
    if (loading) return;
    setLoading(true);
    setSpeaking(false);
    setListening(false);
    window.speechSynthesis.cancel();

    // 1. Append the user's message to the transcript
    const stamp = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    const userMsgId = `user-${Date.now()}`;
    setTranscript((p) => [
      ...p,
      {
        id: userMsgId,
        who: "user",
        text: text,
        t: stamp
      }
    ]);

    // 2. Save user message to backend
    await saveMessage("user", text);

    try {
      const currentUser = getUser();
      const currentUserId = currentUser ? currentUser.id : "20260000-0000-4000-8000-000000000000";

      // 3. Request streaming response from FastAPI POST /api/v1/chat/stream
      const response = await fetch(`${backendUrl}/api/v1/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          user_id: currentUserId,
          message: text
        })
      });

      if (!response.ok) {
        throw new Error(`Streaming failed with status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      
      const aiMsgId = `ai-${Date.now()}`;
      let accumulatedResponseText = "";
      let spokenLength = 0;

      // Add placeholder for AI response
      setTranscript((p) => [
        ...p,
        {
          id: aiMsgId,
          who: "avatar",
          text: "",
          t: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
        }
      ]);

      // Incremental clause/sentence voice synthesis queue
      const queueSpeechChunk = (fullText, isFinal = false) => {
        if (muted || !window.speechSynthesis) return;

        const textToProcess = fullText.slice(spokenLength);
        const sentenceEndRegex = /[.?!:\n]+/;
        const match = textToProcess.match(sentenceEndRegex);

        if (match) {
          const cutIndex = match.index + match[0].length;
          const sentence = textToProcess.slice(0, cutIndex).trim();
          if (sentence) {
            const utterance = new SpeechSynthesisUtterance(sentence);
            utterance.lang = lang;
            utterance.volume = volume[0] / 100;
            window.speechSynthesis.speak(utterance);
            spokenLength += cutIndex;
          }
        } else if (isFinal && textToProcess.trim()) {
          const utterance = new SpeechSynthesisUtterance(textToProcess.trim());
          utterance.lang = lang;
          utterance.volume = volume[0] / 100;
          window.speechSynthesis.speak(utterance);
          spokenLength = fullText.length;
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        const chunkStr = decoder.decode(value);
        const lines = chunkStr.split("\n\n");
        
        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const dataToken = line.slice(6);
            if (dataToken === "[DONE]") break;
            if (dataToken === "[ERROR]") {
              toast.error("Error generating stream response.");
              break;
            }
            
            accumulatedResponseText += dataToken;
            
            // Update transcript text dynamically
            setTranscript((prev) =>
              prev.map((msg) =>
                msg.id === aiMsgId ? { ...msg, text: accumulatedResponseText } : msg
              )
            );

            // Synthesize voice incrementally on clause boundaries
            queueSpeechChunk(accumulatedResponseText, false);
          }
        }
      }

      // Finish remaining unsynthesized text
      queueSpeechChunk(accumulatedResponseText, true);

    } catch (err) {
      console.error("Streaming chat connection error:", err);
      toast.error("Network error. Retrying response...");
      // Auto-retry once on network error
      setTimeout(() => handleSendMessageInternal(text), 1500);
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = () => {
    if (!input.trim()) return;
    const msg = input.trim();
    setInput("");
    handleSendMessageInternal(msg);
  };

  useEffect(() => {
    if (!onCall) return;
    const id = setInterval(() => setCallSecs(s => s + 1), 1000);
    return () => clearInterval(id);
  }, [onCall]);

  useEffect(() => {
    if (!scrollRef.current) return;
    scrollRef.current.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [transcript]);

  const mmss = `${String(Math.floor(callSecs / 60)).padStart(2, "0")}:${String(callSecs % 60).padStart(2, "0")}`;

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 py-6">
      {/* Top status bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <div className="flex items-center gap-3">
          <div className={"h-9 w-9 rounded-full grid place-items-center " + (onCall ? "bg-success/15 text-success" : "bg-muted text-muted-foreground")}>
            <Phone className="h-4 w-4" />
          </div>
          <div>
            <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">Active session</div>
            <div className="font-display text-xl text-ink leading-tight">sx_2026_BSU_8821 • {mmss}</div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="border-border text-foreground bg-paper"><Activity className="h-3 w-3 mr-1 text-success"/> {latency}ms</Badge>
          <Badge variant="outline" className="border-border text-foreground bg-paper">Whisper-v3</Badge>
          <Badge variant="outline" className="border-border text-foreground bg-paper">Llama-3 70B</Badge>
          <Badge variant="outline" className="border-border text-foreground bg-paper">ElevenLabs v2</Badge>
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-5">
        {/* Avatar stage */}
        <div className="lg:col-span-7">
          <div className="relative glass rounded-[1.75rem] p-3">
            <div className="rounded-[1.4rem] overflow-hidden bg-[hsl(36_55%_96%)] relative">
              <Avatar3D variant={variant} speaking={speaking} listening={listening} height={520} />
              
              {/* speech bubble */}
              {captions && transcript.length > 0 && (
                <div className="absolute bottom-24 left-1/2 -translate-x-1/2 max-w-[80%]">
                  <div className="paper-card px-4 py-2.5 shadow-elegant max-h-32 overflow-y-auto">
                    <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">
                      {transcript[transcript.length-1].who === "avatar" ? `${AVATAR_VARIANTS[variant].name} • speaking` : "You • listening"}
                    </div>
                    <div className="text-sm text-ink">{transcript[transcript.length-1].text}</div>
                  </div>
                </div>
              )}
              
              {/* mic + controls */}
              <div className="absolute bottom-4 left-0 right-0 flex items-center justify-center gap-3">
                <ControlBtn onClick={() => setMuted(m => !m)} active={!muted} label={muted ? "Unmute" : "Mute"}>
                  {muted ? <MicOff className="h-5 w-5"/> : <Mic className="h-5 w-5"/>}
                </ControlBtn>
                
                <div className="relative">
                  {listening && (
                    <div className="absolute -top-12 left-1/2 -translate-x-1/2 flex items-center justify-center gap-1 bg-paper/90 border border-border px-3 py-1.5 rounded-full shadow-soft whitespace-nowrap z-10 animate-fade-in">
                      <div className="w-1 h-3 bg-accent rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                      <div className="w-1 h-5 bg-accent rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                      <div className="w-1 h-2 bg-accent rounded-full animate-bounce" style={{ animationDelay: '0.3s' }} />
                      <div className="w-1 h-4 bg-accent rounded-full animate-bounce" style={{ animationDelay: '0.4s' }} />
                      <div className="w-1 h-3 bg-accent rounded-full animate-bounce" style={{ animationDelay: '0.5s' }} />
                      <span className="text-[10px] font-mono text-muted-foreground ml-1">LISTENING</span>
                    </div>
                  )}
                  
                  <button
                    onMouseDown={() => pushTalk && setListening(true)}
                    onMouseUp={() => pushTalk && setListening(false)}
                    onClick={() => {
                      if (pushTalk) return;
                      setListening(l => !l);
                      toast(`Mic ${!listening ? "open" : "closed"}`);
                    }}
                    className={"h-16 w-16 rounded-full grid place-items-center text-primary-foreground shadow-elegant btn-skeu-press transition-all " + (listening ? "bg-accent pulse-ring scale-105" : speaking ? "bg-primary-glow" : "bg-gradient-primary")}>
                    <Mic className="h-7 w-7"/>
                  </button>
                </div>
                
                <ControlBtn onClick={() => setOnCall(c => !c)} active={false} label={onCall ? "End" : "Start"} variant={onCall ? "danger" : "primary"}>
                  {onCall ? <PhoneOff className="h-5 w-5"/> : <Phone className="h-5 w-5"/>}
                </ControlBtn>
              </div>
              
              {/* HUD top */}
              <div className="absolute top-3 left-3 right-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink flex items-center gap-1.5">
                    <span className={"h-2 w-2 rounded-full " + (speaking ? "bg-accent" : listening ? "bg-success animate-pulse" : "bg-muted-foreground")} />
                    {speaking ? "Avatar speaking" : listening ? "Listening" : "Idle"}
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink">Twilio • SIP</span>
                </div>
                <button onClick={() => setCaptions(c => !c)} className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink inline-flex items-center gap-1.5">
                  <Captions className="h-3 w-3"/> CC {captions ? "on" : "off"}
                </button>
              </div>
            </div>
          </div>

          {/* Avatar switcher */}
          <div className="mt-5 paper-card p-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="overline">Avatar inventory</div>
                <div className="font-display text-lg text-ink">Choose your receptionist</div>
              </div>
              <Button variant="outline" size="sm" className="rounded-full"><Sparkles className="h-4 w-4 mr-1.5"/> Suggest by intent</Button>
            </div>
            <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
              {Object.entries(AVATAR_VARIANTS).map(([k, v]) => (
                <button key={k} onClick={() => { setVariant(k); toast.success(`Switched to ${v.name}`); }} className={"rounded-2xl p-3 border text-left transition-all " + (variant === k ? "border-primary bg-primary/5 shadow-soft" : "border-border bg-paper hover:bg-muted")}>
                  <div className="flex items-center gap-3">
                    <div className="h-12 w-12 rounded-xl grid place-items-center" style={{ background: `linear-gradient(135deg, ${v.skin}, ${v.outfit})` }}>
                      <div className="h-6 w-6 rounded-full" style={{ background: v.skin, boxShadow: `0 0 0 2px ${v.hair}` }} />
                    </div>
                    <div>
                      <div className="font-display text-base text-ink leading-tight">{v.name}</div>
                      <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">{v.role}</div>
                    </div>
                  </div>
                  <div className="mt-2 text-[10px] font-mono text-muted-foreground">{v.lang}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right column */}
        <div className="lg:col-span-5 space-y-5">
          {/* Transcript */}
          <div className="paper-card overflow-hidden">
            <div className="p-4 border-b border-border flex items-center justify-between">
              <div>
                <div className="overline">Live transcript</div>
                <div className="font-display text-lg text-ink">Real-time captions</div>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={() => setOnCall(c => !c)} className="text-xs px-2.5 py-1 rounded-full bg-muted text-foreground inline-flex items-center gap-1.5">
                  {onCall ? <Pause className="h-3 w-3"/> : <Play className="h-3 w-3"/>} {onCall ? "Pause" : "Resume"}
                </button>
              </div>
            </div>
            <ScrollArea className="h-[360px]">
              <div ref={scrollRef} className="p-4 space-y-3">
                {transcript.length === 0 && (
                  <div className="text-sm text-muted-foreground italic text-center mt-12">Conversation will appear here…</div>
                )}
                {transcript.map((m) => (
                  <div key={m.id} className={"flex gap-3 " + (m.who === "user" ? "flex-row-reverse" : "")}>
                    <div className={"h-8 w-8 rounded-full grid place-items-center text-xs font-mono shrink-0 " + (m.who === "avatar" ? "bg-gradient-primary text-primary-foreground" : "bg-accent/15 text-accent")}>
                      {m.who === "avatar" ? <Bot className="h-4 w-4"/> : <User className="h-4 w-4"/>}
                    </div>
                    <div className={"max-w-[78%] rounded-2xl px-3.5 py-2.5 text-sm " + (m.who === "avatar" ? "bg-paper border border-border" : "bg-ink text-cream")}>
                      <div className="text-[10px] font-mono uppercase tracking-[0.18em] mb-0.5 opacity-70">{m.who === "avatar" ? AVATAR_VARIANTS[variant].name : "You"} • {m.t}</div>
                      <div className="whitespace-pre-line">{m.text}</div>
                    </div>
                  </div>
                ))}
              </div>
            </ScrollArea>
            
            {/* Direct Message Input */}
            <div className="p-4 border-t border-border bg-paper/50 flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSendMessage();
                  }
                }}
                disabled={loading}
                placeholder={loading ? "Thinking..." : "Type your message..."}
                className="flex-1 bg-background border border-border rounded-xl px-3.5 py-2 text-sm text-ink placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-50"
              />
              <Button
                onClick={handleSendMessage}
                disabled={loading || !input.trim()}
                className="rounded-xl px-4 py-2 bg-gradient-primary text-primary-foreground font-medium text-sm disabled:opacity-50"
              >
                {loading ? "Thinking..." : "Send"}
              </Button>
            </div>
          </div>

          {/* Controls */}
          <div className="paper-card p-5">
            <div className="flex items-center justify-between">
              <div>
                <div className="overline">Voice & language</div>
                <div className="font-display text-lg text-ink">Conversation settings</div>
              </div>
              <Settings2 className="h-4 w-4 text-muted-foreground"/>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5"><Languages className="h-3.5 w-3.5"/> Language</div>
                <Select value={lang} onValueChange={setLang}>
                  <SelectTrigger className="bg-paper border-border"><SelectValue/></SelectTrigger>
                  <SelectContent>
                    {LANGS.map(l => <SelectItem key={l.v} value={l.v}>{l.n}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5"><Volume2 className="h-3.5 w-3.5"/> Volume</div>
                <Slider value={volume} onValueChange={setVolume} max={100} step={1} className="mt-3"/>
                <div className="text-xs text-muted-foreground mt-1">{volume[0]}%</div>
              </div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Toggle label="Push-to-talk" value={pushTalk} onChange={setPushTalk} />
              <Toggle label="Live captions" value={captions} onChange={setCaptions} />
            </div>
            <div className="mt-4 rounded-xl border border-border bg-paper p-3 text-xs text-muted-foreground flex items-start gap-2">
              <Sparkles className="h-4 w-4 text-accent shrink-0 mt-0.5"/>
              <div>Mic input connected via browser SpeechRecognition and token streaming responses are synthesized incrementally.</div>
            </div>
          </div>

          {/* Suggested intents */}
          <div className="paper-card p-5">
            <div className="overline">Quick intents</div>
            <div className="mt-3 flex flex-wrap gap-2">
              {["Admission deadline","Scholarships","Visa support","Hostel allocation","Course catalog","Speak to a human"].map(i => (
                <button key={i} onClick={() => { setInput(i); toast.info(`Intent selected: ${i}`); }} className="text-xs px-3 py-1.5 rounded-full bg-paper border border-border hover:bg-muted inline-flex items-center gap-1.5">
                  {i} <ChevronRight className="h-3 w-3"/>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function ControlBtn({ children, onClick, label, active, variant = "neutral" }) {
  const styles = variant === "danger"
    ? "bg-destructive text-destructive-foreground"
    : variant === "primary"
      ? "bg-gradient-primary text-primary-foreground"
      : active ? "bg-paper text-ink border border-border" : "bg-muted text-foreground/80";
  return (
    <button onClick={onClick} title={label} className={"h-11 w-11 rounded-full grid place-items-center shadow-soft btn-skeu-press " + styles}>{children}</button>
  );
}

function Toggle({ label, value, onChange }) {
  return (
    <label className="flex items-center justify-between gap-3 rounded-xl border border-border bg-paper p-3 cursor-pointer">
      <span className="text-sm">{label}</span>
      <Switch checked={value} onCheckedChange={onChange} />
    </label>
  );
}
