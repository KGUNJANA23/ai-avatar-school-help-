import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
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
  { v: "te-IN", n: "తెలుగు" },
  { v: "bn-IN", n: "বাংলা" },
  { v: "es-ES", n: "Español" },
  { v: "fr-FR", n: "Français" },
  { v: "zh-CN", n: "中文" },
  { v: "ja-JP", n: "日本語" },
  { v: "ar-SA", n: "العربية" }
];

const stripMarkdown = (text) => {
  if (!text) return "";
  return text
    // 1. Remove markdown links: [Link Text](URL) -> Link Text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    // 2. Remove headers: ### Header -> Header
    .replace(/^[#\s]+/gm, "")
    // 3. Remove bold/italic markup: **text** -> text, *text* -> text
    .replace(/[\*_]+/g, "")
    // 4. Remove list bullet marks: * or - at start of lines
    .replace(/^[\s\-\*]+/gm, "")
    // 5. Clean up redundant spaces
    .replace(/\s+/g, " ")
    .trim();
};

const renderMessageText = (text) => {
  if (!text) return "";

  const lines = text.split("\n");
  const elements = [];
  let currentList = [];
  let listType = null;

  const flushList = (key) => {
    if (currentList.length > 0) {
      if (listType === "ul") {
        elements.push(
          <ul key={`ul-${key}`} className="list-disc pl-5 my-2 space-y-1">
            {currentList}
          </ul>
        );
      } else if (listType === "ol") {
        elements.push(
          <ol key={`ol-${key}`} className="list-decimal pl-5 my-2 space-y-1">
            {currentList}
          </ol>
        );
      }
      currentList = [];
      listType = null;
    }
  };

  const inlineParse = (rawText) => {
    let html = rawText
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/\*([^*]+)\*/g, "<em>$1</em>");
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a class="text-indigo-600 dark:text-indigo-400 hover:underline font-semibold" href="$2" target="_blank" rel="noreferrer">$1</a>');

    return <span dangerouslySetInnerHTML={{ __html: html }} />;
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    if (trimmed.startsWith("### ")) {
      flushList(i);
      elements.push(
        <h3 key={i} className="text-sm font-bold text-ink mt-3 mb-1.5 uppercase tracking-wide">
          {inlineParse(trimmed.slice(4))}
        </h3>
      );
    } else if (trimmed.startsWith("## ")) {
      flushList(i);
      elements.push(
        <h2 key={i} className="text-base font-bold text-ink mt-4 mb-2">
          {inlineParse(trimmed.slice(3))}
        </h2>
      );
    } else if (trimmed.startsWith("# ")) {
      flushList(i);
      elements.push(
        <h1 key={i} className="text-lg font-bold text-ink mt-5 mb-2.5">
          {inlineParse(trimmed.slice(2))}
        </h1>
      );
    } else if (trimmed.startsWith("* ") || trimmed.startsWith("- ")) {
      if (listType !== "ul") {
        flushList(i);
        listType = "ul";
      }
      currentList.push(
        <li key={`li-${i}`} className="text-sm text-ink leading-relaxed ml-4 list-disc">
          {inlineParse(trimmed.slice(2))}
        </li>
      );
    } else if (/^\d+\.\s+/.test(trimmed)) {
      if (listType !== "ol") {
        flushList(i);
        listType = "ol";
      }
      const match = trimmed.match(/^\d+\.\s+/);
      currentList.push(
        <li key={`li-${i}`} className="text-sm text-ink leading-relaxed ml-4 list-decimal">
          {inlineParse(trimmed.slice(match[0].length))}
        </li>
      );
    } else {
      flushList(i);
      if (trimmed === "") {
        elements.push(<div key={i} className="h-2" />);
      } else {
        elements.push(
          <p key={i} className="text-sm text-ink leading-relaxed mb-2.5">
            {inlineParse(trimmed)}
          </p>
        );
      }
    }
  }

  flushList(lines.length);
  return elements;
};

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
  const audioQueueRef = useRef([]);
  const isPlayingAudioRef = useRef(false);
  const activeAudioRef = useRef(null);
  const lastSpeakingTimeRef = useRef(0);
  const lastAvatarTextRef = useRef("");
  const navigatedRef = useRef(false);

  const navigate = useNavigate();

  const [sessionId] = useState(() => window.crypto && window.crypto.randomUUID ? window.crypto.randomUUID() : `session-${Date.now()}`);
  const backendUrl = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";

  // Listen to Auth State changes in Layout
  useEffect(() => {
    const handleAuthChange = () => {
      setAuthTrigger(prev => prev + 1);
    };

    window.addEventListener("aether_auth_success", handleAuthChange);
    window.addEventListener("aether_auth_logout", handleAuthChange);

    return () => {
      window.removeEventListener("aether_auth_success", handleAuthChange);
      window.removeEventListener("aether_auth_logout", handleAuthChange);
    };
  }, []);

  // Initialize or fetch the user-specific chat session
  useEffect(() => {
    const initializeSession = async () => {
      const { request, getToken } = await import("@/lib/api");
      const token = getToken();
      if (!token) {
        // Anonymous/Demo mode: use default session ID with compat endpoints
        setActiveSessionId("20260000-0000-4000-8000-000000008821");
        return;
      }

      try {
        const res = await request("/api/v1/chat/sessions");
        if (res.ok) {
          const data = await res.json();
          if (data.items && data.items.length > 0) {
            // Re-use user's most recent session
            setActiveSessionId(data.items[0].id);
          } else {
            // Create a new session for the logged in user
            const createRes = await request("/api/v1/chat/sessions", {
              method: "POST",
              body: JSON.stringify({ session_title: "Campus Chat" })
            });
            if (createRes.ok) {
              const newSession = await createRes.json();
              setActiveSessionId(newSession.id);
            } else {
              setActiveSessionId("20260000-0000-4000-8000-000000008821");
            }
          }
        } else {
          setActiveSessionId("20260000-0000-4000-8000-000000008821");
        }
      } catch (err) {
        console.error("Failed to initialize authenticated session:", err);
        setActiveSessionId("20260000-0000-4000-8000-000000008821");
      }
    };

    initializeSession();
  }, [backendUrl, authTrigger]);

  // Load chat history from backend when activeSessionId becomes available
  useEffect(() => {
    if (!activeSessionId) return;

    const loadHistory = async () => {
      const { request, getToken } = await import("@/lib/api");
      const token = getToken();

      try {
        const url = token
          ? `/api/v1/chat/sessions/${activeSessionId}/messages`
          : `/api/v1/chat/messages/${activeSessionId}`;

        const res = await request(url);
        if (res.ok) {
          const data = await res.json();
          const items = data.items || data;
          if (items && items.length > 0) {
            const formatted = items.map(m => {
              const date = new Date(m.created_at || m.timestamp);
              const stamp = date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
              return {
                id: m.id,
                who: m.sender,
                text: m.message,
                t: stamp,
                avatarVariant: m.sender === "avatar" ? "aria" : null
              };
            });
            setTranscript(formatted);
            idxRef.current = formatted.length;
          } else {
            setTranscript([]);
            idxRef.current = 0;
          }
        }
      } catch (err) {
        console.error("Failed to load chat history:", err);
      }
    };
    loadHistory();
  }, [backendUrl, activeSessionId, authTrigger]);

  // Synchronize Avatar speaking animation state with native browser SpeechSynthesis
  useEffect(() => {
    const checkSpeaking = setInterval(() => {
      const isCurrentlySpeaking = isPlayingAudioRef.current || (window.speechSynthesis && window.speechSynthesis.speaking && !muted);
      if (isCurrentlySpeaking) {
        lastSpeakingTimeRef.current = Date.now();
      }
      setSpeaking(isCurrentlySpeaking);
    }, 100);
    return () => clearInterval(checkSpeaking);
  }, [muted]);

  // Helper to save message to backend
  const saveMessage = async (who, text) => {
    if (!activeSessionId) return;
    try {
      const { request, getToken } = await import("@/lib/api");
      const token = getToken();

      const url = token
        ? `/api/v1/chat/sessions/${activeSessionId}/messages`
        : `/api/v1/chat/messages`;

      const payload = token
        ? { sender: who, message: text }
        : { session_id: activeSessionId, sender: who, message: text };

      await request(url, {
        method: "POST",
        body: JSON.stringify(payload)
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
        const isCurrentlySpeaking = isPlayingAudioRef.current || (window.speechSynthesis && window.speechSynthesis.speaking);
        const timeSinceSpeaking = Date.now() - lastSpeakingTimeRef.current;
        if (isCurrentlySpeaking || timeSinceSpeaking < 1500) {
          console.log("Ignored microphone input to prevent echo (avatar is speaking or just finished).");
          setListening(false);
          return;
        }
        const resultIndex = event.resultIndex;
        const transcriptText = event.results[resultIndex][0].transcript;
        const cleanText = transcriptText.trim();
        if (!cleanText) return;

        // Anti-echo: Software text similarity check
        const userText = cleanText.toLowerCase();
        const avatarText = lastAvatarTextRef.current.toLowerCase();
        if (userText.length > 10 && avatarText) {
          const userWords = userText.split(/\s+/).filter(w => w.length > 2);
          if (userWords.length >= 3) {
            const matches = userWords.filter(w => avatarText.includes(w));
            if (matches.length / userWords.length >= 0.7) {
              console.log("Ignored microphone input due to text similarity (software echo cancellation).");
              setListening(false);
              return;
            }
          }
        }

        handleSendMessageInternal(cleanText);
      };

      rec.onerror = (e) => {
        console.error("STT voice recognition error:", e);
      };

      rec.onend = () => {
        if (listening && !pushTalk) {
          try { rec.start(); } catch (_) { }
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
        if (activeAudioRef.current) {
          activeAudioRef.current.pause();
        }
        audioQueueRef.current = [];
        isPlayingAudioRef.current = false;
        setSpeaking(false);
        recognitionRef.current.start();
      } catch (_) { }
    } else {
      try { recognitionRef.current.stop(); } catch (_) { }
    }
  }, [listening]);

  const handleSendMessageInternal = async (text) => {
    if (loading) return;
    setLoading(true);
    setSpeaking(false);
    setListening(false);
    window.speechSynthesis.cancel();
    if (activeAudioRef.current) {
      activeAudioRef.current.pause();
    }
    audioQueueRef.current = [];
    isPlayingAudioRef.current = false;
    navigatedRef.current = false;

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

      // Load persona settings from localStorage if available
      let customTone = null;
      let customPrompt = null;
      try {
        const stored = localStorage.getItem("aether_personas");
        if (stored) {
          const personas = JSON.parse(stored);
          if (personas[variant]) {
            customTone = personas[variant].tone;
            customPrompt = personas[variant].systemPrompt;
          }
        }
      } catch (e) {
        console.error("Failed to parse local personas", e);
      }

      // 3. Request streaming response from FastAPI POST /api/v1/chat/stream
      const response = await fetch(`${backendUrl}/api/v1/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          user_id: currentUserId,
          message: text,
          language: lang,
          avatar: variant,
          tone: customTone,
          customPrompt: customPrompt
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
          avatarVariant: variant,
          text: "",
          t: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
        }
      ]);

      // Incremental clause/sentence voice synthesis queue
      const queueSpeechChunk = (fullText, isFinal = false) => {
        if (muted || !window.speechSynthesis) return;

        let textToProcess = fullText.slice(spokenLength);
        // Only split on commas for non-English to prevent native TTS stuttering
        const sentenceEndRegex = lang === "en-US" ? /[.?!:\n]+/ : /[.?!:\n,।]+/;
        let match = textToProcess.match(sentenceEndRegex);

        const playNextAudio = () => {
          if (audioQueueRef.current.length === 0) {
            isPlayingAudioRef.current = false;
            setSpeaking(false);
            return;
          }
          isPlayingAudioRef.current = true;
          setSpeaking(true);
          const nextUrl = audioQueueRef.current.shift();
          const audio = new Audio(nextUrl);
          audio.playbackRate = 1.15;
          activeAudioRef.current = audio;
          audio.onended = () => {
            playNextAudio();
          };
          audio.onerror = () => {
            playNextAudio();
          };
          audio.play().catch((err) => {
            console.error("Audio playback error:", err);
            playNextAudio();
          });
        };

        const speakText = (text) => {
          // Strip any markdown or navigation tokens remaining from raw chunks
          const cleanText = text.replace(/\[NAVIGATE:.+?\]/g, "").replace(/[*#_`~]/g, "");

          if (lang && lang !== "en-US") {
            try {
              const langCode = lang.split("-")[0];
              const ttsUrl = `${backendUrl}/api/v1/google-tts?text=${encodeURIComponent(cleanText)}&lang=${langCode}`;

              // Queue the new audio segment and start player if idle
              audioQueueRef.current.push(ttsUrl);
              if (!isPlayingAudioRef.current) {
                playNextAudio();
              }
              return;
            } catch (e) {
              console.warn("Google Translate TTS proxy failed, using local fallback", e);
            }
          }
          fallbackLocalSpeech(cleanText);
        };

        const fallbackLocalSpeech = (cleanText) => {
          const voices = window.speechSynthesis.getVoices();
          const utterance = new SpeechSynthesisUtterance(cleanText);
          utterance.lang = lang;
          utterance.volume = volume[0] / 100;
          utterance.rate = 1.15;

          const langNamesMap = {
            "hi-IN": "hindi",
            "te-IN": "telugu",
            "bn-IN": "bengali",
            "es-ES": "spanish",
            "fr-FR": "french",
            "zh-CN": "chinese",
            "ja-JP": "japanese",
            "ar-SA": "arabic",
            "en-US": "english"
          };
          const targetName = langNamesMap[lang] || "";

          const targetVoice = voices.find(v => {
            const vLang = v.lang.replace('_', '-').toLowerCase();
            const qLang = lang.toLowerCase();
            return vLang === qLang ||
              vLang.startsWith(qLang.split("-")[0]) ||
              (targetName && v.name.toLowerCase().includes(targetName));
          });
          if (targetVoice) {
            utterance.voice = targetVoice;
          }
          window.speechSynthesis.speak(utterance);
        };

        while (match) {
          const cutIndex = match.index + match[0].length;
          const sentence = textToProcess.slice(0, cutIndex).trim();
          if (sentence) {
            speakText(sentence);
          }
          spokenLength += cutIndex;
          textToProcess = fullText.slice(spokenLength);
          match = textToProcess.match(sentenceEndRegex);
        }

        if (isFinal && textToProcess.trim()) {
          speakText(textToProcess.trim());
          spokenLength = fullText.length;
        }
      };

      let buffer = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        let lineEndIdx;
        while ((lineEndIdx = buffer.indexOf("\n")) !== -1) {
          const line = buffer.slice(0, lineEndIdx).trim();
          buffer = buffer.slice(lineEndIdx + 1);

          if (line.startsWith("data: ")) {
            let dataToken = line.slice(6).trim();
            if (!dataToken) continue;

            try {
              dataToken = JSON.parse(dataToken);
            } catch (_) {
              // fallback if not valid JSON
            }

            if (dataToken === "[DONE]") break;
            if (dataToken === "[ERROR]") {
              toast.error("Error generating stream response.");
              break;
            }

            accumulatedResponseText += dataToken;
            lastAvatarTextRef.current = accumulatedResponseText;

            // Check for navigation command
            const navMatch = accumulatedResponseText.match(/\[NAVIGATE:(.+?)\]/);
            if (navMatch && !navigatedRef.current) {
              navigatedRef.current = true;
              const route = navMatch[1].trim();
              navigate(route);
            }

            // Update transcript text dynamically, hiding the navigation token
            setTranscript((prev) =>
              prev.map((msg) =>
                msg.id === aiMsgId ? { ...msg, text: accumulatedResponseText.replace(/\[NAVIGATE:.+?\]/g, "") } : msg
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
      toast.error("Network error. Please try again.");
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
          <Badge variant="outline" className="border-border text-foreground bg-paper"><Activity className="h-3 w-3 mr-1 text-success" /> {latency}ms</Badge>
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
                      {transcript[transcript.length - 1].who === "avatar" ? `${AVATAR_VARIANTS[variant].name} • speaking` : "You • listening"}
                    </div>
                    <div className="text-sm text-ink whitespace-pre-wrap">{renderMessageText(transcript[transcript.length - 1].text)}</div>
                  </div>
                </div>
              )}

              {/* mic + controls */}
              <div className="absolute bottom-4 left-0 right-0 flex items-center justify-center gap-3">
                <ControlBtn onClick={() => setMuted(m => !m)} active={!muted} label={muted ? "Unmute" : "Mute"}>
                  {muted ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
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
                    <Mic className="h-7 w-7" />
                  </button>
                </div>

                <ControlBtn onClick={() => setOnCall(c => !c)} active={false} label={onCall ? "End" : "Start"} variant={onCall ? "danger" : "primary"}>
                  {onCall ? <PhoneOff className="h-5 w-5" /> : <Phone className="h-5 w-5" />}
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
                  <Captions className="h-3 w-3" /> CC {captions ? "on" : "off"}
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
              <Button variant="outline" size="sm" className="rounded-full"><Sparkles className="h-4 w-4 mr-1.5" /> Suggest by intent</Button>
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
                  {onCall ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />} {onCall ? "Pause" : "Resume"}
                </button>
              </div>
            </div>
            <ScrollArea className="h-[360px]">
              <div ref={scrollRef} className="p-4 space-y-3">
                {transcript.length === 0 && (
                  <div className="text-sm text-muted-foreground italic text-center mt-12">Conversation will appear here…</div>
                )}
                {transcript.map((m) => {
                  const isUser = m.who === "user";
                  const avatarId = m.avatarVariant || variant;
                  let bubbleClass = "bg-slate-100 text-slate-900 border border-slate-200";
                  if (isUser) bubbleClass = "bg-blue-600 text-white";
                  else if (avatarId === "aria") bubbleClass = "bg-rose-50 text-rose-900 border border-rose-200";
                  else if (avatarId === "kai") bubbleClass = "bg-emerald-50 text-emerald-900 border border-emerald-200";

                  return (
                    <div key={m.id} className={"flex gap-3 " + (isUser ? "flex-row-reverse" : "")}>
                      <div className={"h-8 w-8 rounded-full grid place-items-center text-xs font-mono shrink-0 " + (isUser ? "bg-blue-600/20 text-blue-600" : "bg-gradient-primary text-primary-foreground")}>
                        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                      </div>
                      <div className={"max-w-[78%] rounded-2xl px-3.5 py-2.5 text-sm shadow-sm " + bubbleClass}>
                        <div className="text-[10px] font-mono uppercase tracking-[0.18em] mb-0.5 opacity-70">
                          {isUser ? "You" : AVATAR_VARIANTS[avatarId]?.name || "Avatar"} • {m.t}
                        </div>
                        <div className="whitespace-pre-line">{m.text}</div>
                      </div>
                    </div>
                  );
                })}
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
              <Settings2 className="h-4 w-4 text-muted-foreground" />
            </div>
            <div className="mt-4 grid grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5"><Languages className="h-3.5 w-3.5" /> Language</div>
                <Select value={lang} onValueChange={setLang}>
                  <SelectTrigger className="bg-paper border-border"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {LANGS.map(l => <SelectItem key={l.v} value={l.v}>{l.n}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5"><Volume2 className="h-3.5 w-3.5" /> Volume</div>
                <Slider value={volume} onValueChange={setVolume} max={100} step={1} className="mt-3" />
                <div className="text-xs text-muted-foreground mt-1">{volume[0]}%</div>
              </div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Toggle label="Push-to-talk" value={pushTalk} onChange={setPushTalk} />
              <Toggle label="Live captions" value={captions} onChange={setCaptions} />
            </div>
            <div className="mt-4 rounded-xl border border-border bg-paper p-3 text-xs text-muted-foreground flex items-start gap-2">
              <Sparkles className="h-4 w-4 text-accent shrink-0 mt-0.5" />
              <div>Mic input connected via browser SpeechRecognition and token streaming responses are synthesized incrementally.</div>
            </div>
          </div>

          {/* Suggested intents */}
          <div className="paper-card p-5">
            <div className="overline">Quick intents</div>
            <div className="mt-3 flex flex-wrap gap-2">
              {["Admission deadline", "Scholarships", "Visa support", "Hostel allocation", "Course catalog", "Speak to a human"].map(i => (
                <button key={i} onClick={() => { setInput(i); toast.info(`Intent selected: ${i}`); }} className="text-xs px-3 py-1.5 rounded-full bg-paper border border-border hover:bg-muted inline-flex items-center gap-1.5">
                  {i} <ChevronRight className="h-3 w-3" />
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
