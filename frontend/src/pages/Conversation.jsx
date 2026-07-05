import React, { useEffect, useRef, useState, useCallback } from "react";
import Avatar3D, { AVATAR_VARIANTS } from "@/components/Avatar3D";
import {
	Mic,
	MicOff,
	Languages,
	Volume2,
	Activity,
	ChevronRight,
	Sparkles,
	Bot,
	User,
	Settings2,
	Captions,
	Check,
} from "lucide-react";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import {
	Select,
	SelectContent,
	SelectItem,
	SelectTrigger,
	SelectValue,
} from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";

const LANGS = [
	{ v: "en-US", n: "English (US)" },
	{ v: "hi-IN", n: "हिन्दी" },
	{ v: "bn-IN", n: "বাংলা" },
	{ v: "es-ES", n: "Español" },
	{ v: "fr-FR", n: "Français" },
	{ v: "zh-CN", n: "中文" },
	{ v: "ja-JP", n: "日本語" },
	{ v: "ar-SA", n: "العربية" },
];

export default function Conversation() {
	const [variant, setVariant] = useState("aria");
	const [lang, setLang] = useState("en-US");
	const [muted, setMuted] = useState(false);
	const [captions, setCaptions] = useState(true);
	const [volume, setVolume] = useState([72]);
	const [transcript, setTranscript] = useState([]);
	const [speaking, setSpeaking] = useState(false);
	const [currentSpeechInput, setCurrentSpeechInput] = useState("");
	const [callSecs, setCallSecs] = useState(0);
	const [latency, setLatency] = useState(0);

	const scrollRef = useRef(null);
	const wsRef = useRef(null);
	const recognitionRef = useRef(null);
	const startTimeRef = useRef(null);
	const silenceTimerRef = useRef(null);

	const langRef = useRef(lang);
	const volumeRef = useRef(volume);
	const speechInputRef = useRef(currentSpeechInput);
	const handleSendTriggerRef = useRef(null);

	useEffect(() => {
		langRef.current = lang;
	}, [lang]);

	useEffect(() => {
		volumeRef.current = volume;
	}, [volume]);

	useEffect(() => {
		speechInputRef.current = currentSpeechInput;
	}, [currentSpeechInput]);

	const handleSendTrigger = useCallback(() => {
		const textToSend = speechInputRef.current;
		if (!textToSend.trim() || speaking) return;

		if (silenceTimerRef.current) {
			clearTimeout(silenceTimerRef.current);
		}

		window.speechSynthesis.cancel();
		setCurrentSpeechInput("");

		const stamp = new Date().toLocaleTimeString([], {
			hour: "2-digit",
			minute: "2-digit",
			second: "2-digit",
		});
		setTranscript((p) => [
			...p.slice(-20),
			{
				who: "user",
				text: textToSend,
				t: stamp,
				id: Date.now(),
			},
		]);

		if (
			wsRef.current &&
			wsRef.current.readyState === WebSocket.OPEN
		) {
			startTimeRef.current = Date.now();
			wsRef.current.send(
				JSON.stringify({
					type: "user_input",
					who: "user",
					text: textToSend,
				}),
			);
		}
	}, [speaking]);

	useEffect(() => {
		handleSendTriggerRef.current = handleSendTrigger;
	}, [handleSendTrigger]);

	useEffect(() => {
		const ws = new WebSocket("ws://localhost:8000/ws/conversation");
		wsRef.current = ws;

		ws.onmessage = (event) => {
			if (startTimeRef.current) {
				setLatency(Date.now() - startTimeRef.current);
			}
			const data = JSON.parse(event.data);
			const responseText = data.text;
			const responseWho = data.who;

			if (responseText) {
				const stamp = new Date().toLocaleTimeString(
					[],
					{
						hour: "2-digit",
						minute: "2-digit",
						second: "2-digit",
					},
				);
				setTranscript((p) => [
					...p.slice(-20),
					{
						who: responseWho,
						text: responseText,
						t: stamp,
						id: Date.now(),
					},
				]);

				setSpeaking(true);

				const utterance = new SpeechSynthesisUtterance(
					responseText,
				);
				utterance.lang = langRef.current;
				utterance.volume = volumeRef.current[0] / 100;

				utterance.onend = () => {
					setSpeaking(false);
				};

				window.speechSynthesis.speak(utterance);
			}
		};

		return () => {
			ws.close();
		};
	}, []); // Empty dependency array keeps WebSocket open across settings changes

	useEffect(() => {
		const SpeechRecognition =
			window.SpeechRecognition ||
			window.webkitSpeechRecognition;
		if (!SpeechRecognition) return;

		if (muted || speaking) {
			if (recognitionRef.current) {
				recognitionRef.current.stop();
				recognitionRef.current = null;
			}
			return;
		}

		const rec = new SpeechRecognition();
		rec.continuous = true;
		rec.interimResults = true;
		rec.lang = lang;

		rec.onend = () => {
			if (!muted && !speaking) {
				try {
					rec.start();
				} catch (e) {}
			}
		};

		rec.onresult = (e) => {
			let interimTranscript = "";
			let finalFound = false;
			for (let i = e.resultIndex; i < e.results.length; ++i) {
				if (e.results[i].isFinal) {
					finalFound = true;
					setCurrentSpeechInput((p) =>
						(
							p +
							" " +
							e.results[i][0]
								.transcript
						).trim(),
					);
				} else {
					interimTranscript +=
						e.results[i][0].transcript;
				}
			}

			// Auto-trigger transcript send after 1.5s of silence following final speech capture
			if (finalFound) {
				if (silenceTimerRef.current) {
					clearTimeout(silenceTimerRef.current);
				}
				silenceTimerRef.current = setTimeout(() => {
					if (handleSendTriggerRef.current) {
						handleSendTriggerRef.current();
					}
				}, 1500);
			}
		};

		recognitionRef.current = rec;
		rec.start();

		return () => {
			if (recognitionRef.current) {
				recognitionRef.current.stop();
			}
			if (silenceTimerRef.current) {
				clearTimeout(silenceTimerRef.current);
			}
		};
	}, [muted, lang, speaking]);

	useEffect(() => {
		const id = setInterval(() => setCallSecs((s) => s + 1), 1000);
		return () => clearInterval(id);
	}, []);

	useEffect(() => {
		if (!scrollRef.current) return;
		scrollRef.current.scrollTo({
			top: scrollRef.current.scrollHeight,
			behavior: "smooth",
		});
	}, [transcript]);

	const mmss = `${String(Math.floor(callSecs / 60)).padStart(2, "0")}:${String(callSecs % 60).padStart(2, "0")}`;

	return (
		<div className="mx-auto max-w-7xl px-4 sm:px-6 py-6">
			<div className="flex flex-wrap items-center justify-between gap-3 mb-5">
				<div className="flex items-center gap-3">
					<div
						className={
							"h-9 w-9 rounded-full grid place-items-center bg-success/15 text-success"
						}
					>
						<Mic className="h-4 w-4" />
					</div>
					<div>
						<div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground">
							Active session
						</div>
						<div className="font-display text-xl text-ink leading-tight">
							sx_2026_ARI_8821 •{" "}
							{mmss}
						</div>
					</div>
				</div>
				<div className="flex items-center gap-2">
					<Badge
						variant="outline"
						className="border-border text-foreground bg-paper"
					>
						<Activity className="h-3 w-3 mr-1 text-success" />{" "}
						{latency}ms
					</Badge>
					<Badge
						variant="outline"
						className="border-border text-foreground bg-paper"
					>
						WebSpeech STT
					</Badge>
					<Badge
						variant="outline"
						className="border-border text-foreground bg-paper"
					>
						Llama 3 Cerebras
					</Badge>
					<Badge
						variant="outline"
						className="border-border text-foreground bg-paper"
					>
						WebSpeech TTS
					</Badge>
				</div>
			</div>

			<div className="grid lg:grid-cols-12 gap-5">
				<div className="lg:col-span-7">
					<div className="relative glass rounded-[1.75rem] p-3">
						<div className="rounded-[1.4rem] overflow-hidden bg-[hsl(36_55%_96%)] relative">
							<Avatar3D
								variant={
									variant
								}
								speaking={
									speaking
								}
								listening={
									!muted &&
									!speaking
								}
								height={520}
							/>

							{captions &&
								(transcript.length >
									0 ||
									currentSpeechInput) && (
									<div className="absolute bottom-36 left-1/2 -translate-x-1/2 max-w-[80%] w-full">
										<div className="paper-card px-4 py-2.5 shadow-elegant max-w-[340px] mx-auto">
											<div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">
												{speaking
													? `${AVATAR_VARIANTS[variant].name} • speaking`
													: "You • captured speech"}
											</div>
											<div className="text-sm text-ink break-words whitespace-pre-wrap">
												{speaking
													? transcript[
															transcript.length -
																1
														]
															?.text
													: currentSpeechInput ||
														"Start speaking..."}
											</div>
										</div>
									</div>
								)}

							<div className="absolute bottom-4 left-4 right-4 flex flex-col items-center gap-3">
								{/* Manual Text Input Fallback (for Brave & Mic access issues) */}
								<div className="w-full max-w-[80%] flex gap-2">
									<input
										type="text"
										value={
											currentSpeechInput
										}
										onChange={(
											e,
										) =>
											setCurrentSpeechInput(
												e
													.target
													.value,
											)
										}
										onKeyDown={(
											e,
										) => {
											if (
												e.key ===
												"Enter"
											) {
												handleSendTrigger();
											}
										}}
										placeholder="Type a message or speak..."
										disabled={
											speaking
										}
										className="w-full px-4 py-2.5 rounded-full border border-border bg-paper/90 backdrop-blur text-sm text-ink placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary shadow-elegant disabled:opacity-40"
									/>
								</div>

								{/* Controls */}
								<div className="flex items-center justify-center gap-4">
									<button
										onClick={() =>
											setMuted(
												(
													m,
												) =>
													!m,
											)
										}
										disabled={
											speaking
										}
										className={
											"h-12 w-12 rounded-full grid place-items-center text-primary-foreground shadow-elegant btn-skeu-press disabled:opacity-40 " +
											(muted
												? "bg-destructive shadow-soft"
												: "bg-muted text-foreground/80")
										}
									>
										{muted ? (
											<MicOff className="h-5 w-5" />
										) : (
											<Mic className="h-5 w-5" />
										)}
									</button>

									<button
										onClick={
											handleSendTrigger
										}
										disabled={
											speaking ||
											!currentSpeechInput.trim()
										}
										className={
											"h-16 w-16 rounded-full grid place-items-center text-primary-foreground shadow-elegant btn-skeu-press transition-all disabled:opacity-40 disabled:scale-95 " +
											(speaking
												? "bg-primary-glow"
												: "bg-gradient-primary active:scale-95")
										}
									>
										<Check className="h-8 w-8" />
									</button>
								</div>
							</div>

							<div className="absolute top-3 left-3 right-3 flex items-center justify-between">
								<div className="flex items-center gap-2">
									<span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink flex items-center gap-1.5">
										<span
											className={
												"h-2 w-2 rounded-full " +
												(muted
													? "bg-destructive"
													: speaking
														? "bg-accent"
														: "bg-success animate-pulse")
											}
										/>
										{muted
											? "Muted"
											: speaking
												? "Avatar speaking"
												: "Listening"}
									</span>
									<span className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink">
										WebRTC
										•
										WS
									</span>
								</div>
								<button
									onClick={() =>
										setCaptions(
											(
												c,
											) =>
												!c,
										)
									}
									className="px-2.5 py-1 rounded-full bg-paper/85 border border-border text-[10px] font-mono uppercase tracking-[0.18em] text-ink inline-flex items-center gap-1.5"
								>
									<Captions className="h-3 w-3" />{" "}
									CC{" "}
									{captions
										? "on"
										: "off"}
								</button>
							</div>
						</div>
					</div>

					<div className="mt-5 paper-card p-4">
						<div className="flex items-center justify-between">
							<div>
								<div className="overline">
									Avatar
									inventory
								</div>
								<div className="font-display text-lg text-ink">
									Choose
									your
									receptionist
								</div>
							</div>
						</div>
						<div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
							{Object.entries(
								AVATAR_VARIANTS,
							).map(([k, v]) => (
								<button
									key={k}
									onClick={() =>
										setVariant(
											k,
										)
									}
									className={
										"rounded-2xl p-3 border text-left transition-all " +
										(variant ===
										k
											? "border-primary bg-primary/5 shadow-soft"
											: "border-border bg-paper hover:bg-muted")
									}
								>
									<div className="flex items-center gap-3">
										<div
											className="h-12 w-12 rounded-xl grid place-items-center"
											style={{
												background: `linear-gradient(135deg, ${v.skin}, ${v.outfit})`,
											}}
										>
											<div
												className="h-6 w-6 rounded-full"
												style={{
													background: v.skin,
													boxShadow: `0 0 0 2px ${v.hair}`,
												}}
											/>
										</div>
										<div>
											<div className="font-display text-base text-ink leading-tight">
												{
													v.name
												}
											</div>
											<div className="text-[10px] font-mono uppercase tracking-[0.18em] text-muted-foreground">
												{
													v.role
												}
											</div>
										</div>
									</div>
									<div className="mt-2 text-[10px] font-mono text-muted-foreground">
										{
											v.lang
										}
									</div>
								</button>
							))}
						</div>
					</div>
				</div>

				<div className="lg:col-span-5 space-y-5">
					<div className="paper-card overflow-hidden">
						<div className="p-4 border-b border-border flex items-center justify-between">
							<div>
								<div className="overline">
									Live
									transcript
								</div>
								<div className="font-display text-lg text-ink">
									Real-time
									captions
								</div>
							</div>
						</div>
						<ScrollArea className="h-[360px]">
							<div
								ref={scrollRef}
								className="p-4 space-y-3"
							>
								{transcript.length ===
									0 && (
									<div className="text-sm text-muted-foreground italic text-center mt-12">
										Conversation
										will
										appear
										here…
									</div>
								)}
								{transcript.map(
									(m) => (
										<div
											key={
												m.id
											}
											className={
												"flex gap-3 " +
												(m.who ===
												"user"
													? "flex-row-reverse"
													: "")
											}
										>
											<div
												className={
													"h-8 w-8 rounded-full grid place-items-center text-xs font-mono shrink-0 " +
													(m.who ===
													"avatar"
														? "bg-gradient-primary text-primary-foreground"
														: "bg-accent/15 text-accent")
												}
											>
												{m.who ===
												"avatar" ? (
													<Bot className="h-4 w-4" />
												) : (
													<User className="h-4 w-4" />
												)}
											</div>
											<div
												className={
													"max-w-[78%] rounded-2xl px-3.5 py-2.5 text-sm " +
													(m.who ===
													"avatar"
														? "bg-paper border border-border"
														: "bg-ink text-cream")
												}
											>
												<div className="text-[10px] font-mono uppercase tracking-[0.18em] mb-0.5 opacity-70">
													{m.who ===
													"avatar"
														? AVATAR_VARIANTS[
																variant
															]
																.name
														: "You"}{" "}
													•{" "}
													{
														m.t
													}
												</div>
												<div>
													{
														m.text
													}
												</div>
											</div>
										</div>
									),
								)}
							</div>
						</ScrollArea>
					</div>

					<div className="paper-card p-5">
						<div className="flex items-center justify-between">
							<div>
								<div className="overline">
									Voice &
									language
								</div>
								<div className="font-display text-lg text-ink">
									Conversation
									settings
								</div>
							</div>
							<Settings2 className="h-4 w-4 text-muted-foreground" />
						</div>
						<div className="mt-4 grid grid-cols-2 gap-4">
							<div>
								<div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5">
									<Languages className="h-3.5 w-3.5" />{" "}
									Language
								</div>
								<Select
									value={
										lang
									}
									onValueChange={
										setLang
									}
								>
									<SelectTrigger className="bg-paper border-border">
										<SelectValue />
									</SelectTrigger>
									<SelectContent>
										{LANGS.map(
											(
												l,
											) => (
												<SelectItem
													key={
														l.v
													}
													value={
														l.v
													}
												>
													{
														l.n
													}
												</SelectItem>
											),
										)}
									</SelectContent>
								</Select>
							</div>
							<div>
								<div className="text-xs font-mono uppercase tracking-[0.18em] text-muted-foreground mb-1.5 inline-flex items-center gap-1.5">
									<Volume2 className="h-3.5 w-3.5" />{" "}
									Volume
								</div>
								<Slider
									value={
										volume
									}
									onValueChange={
										setVolume
									}
									max={
										100
									}
									step={1}
									className="mt-3"
								/>
								<div className="text-xs text-muted-foreground mt-1">
									{
										volume[0]
									}
									%
								</div>
							</div>
						</div>
						<div className="mt-4 grid grid-cols-1 gap-3">
							<Toggle
								label="Live captions"
								value={captions}
								onChange={
									setCaptions
								}
							/>
						</div>
						<div className="mt-4 rounded-xl border border-border bg-paper p-3 text-xs text-muted-foreground flex items-start gap-2">
							<Sparkles className="h-4 w-4 text-accent shrink-0 mt-0.5" />
							<div>
								Audio streaming
								live via local
								WebSpeech
								implementations
								into production
								native
								WebSockets
								orchestrations.
							</div>
						</div>
					</div>

					<div className="paper-card p-5">
						<div className="overline">
							Quick intents
						</div>
						<div className="mt-3 flex flex-wrap gap-2">
							{[
								"Admission deadline",
								"Scholarships",
								"Visa support",
								"Hostel allocation",
								"Course catalog",
								"Speak to a human",
							].map((i) => (
								<button
									key={i}
									disabled={
										speaking
									}
									onClick={() => {
										setCurrentSpeechInput(
											i,
										);
									}}
									className="text-xs px-3 py-1.5 rounded-full bg-paper border border-border hover:bg-muted inline-flex items-center gap-1.5 disabled:opacity-40"
								>
									{i}{" "}
									<ChevronRight className="h-3 w-3" />
								</button>
							))}
						</div>
					</div>
				</div>
			</div>
		</div>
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
