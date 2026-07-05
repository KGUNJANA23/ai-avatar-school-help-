import express from "express";
import { WebSocketServer } from "ws";
import axios from "axios";
import dotenv from "dotenv";
import https from "https";

dotenv.config();

const app = express();
const port = process.env.PORT || 8000;

app.use(express.json());

// Persistent HTTPS agent to keep connections alive and prevent handshake latency
const httpsAgent = new https.Agent({
	keepAlive: true,
	maxSockets: 100,
	keepAliveMsecs: 1000,
});

app.get("/api/v1/chat/messages/:id", (req, res) => {
	res.json([]);
});

const server = app.listen(port, () => {});

const wss = new WebSocketServer({ server, path: "/ws/conversation" });

wss.on("headers", (headers, req) => {
	console.log(`[WS Headers] Incoming request from ${req.headers.origin || "unknown origin"} to ${req.url}`);
});

wss.on("connection", (ws, req) => {
	console.log(`[WS Connection] Client connected from ${req.socket.remoteAddress}`);
	
	ws.on("message", async (message) => {
		console.log(`[WS Message] Received: ${message}`);
		try {
			const clientMsg = JSON.parse(message);

			if (clientMsg.type === "user_input") {
				const aiResponse = await callCerebras(
					clientMsg.text,
				);

				const responsePayload = JSON.stringify({
					type: "avatar_response",
					who: "avatar",
					text: aiResponse,
				});

				console.log(`[WS Send] Sending response to client`);
				ws.send(responsePayload);
			}
		} catch (err) {
			console.error("[WS Error] Error processing message:", err);
		}
	});

	ws.on("close", (code, reason) => {
		console.log(`[WS Connection] Client disconnected. Code: ${code}, Reason: ${reason || "none"}`);
	});

	ws.on("error", (err) => {
		console.error("[WS Connection Error] Socket error:", err);
	});
});

async function callCerebras(userPrompt) {
	const apiKey = process.env.CEREBRAS_API_KEY;
	const url = "https://api.cerebras.ai/v1/chat/completions";
	const model = process.env.CEREBRAS_MODEL || "gemma-4-31b";

	// Graceful fallback for offline demo testing when no API key is set
	if (!apiKey) {
		const prompt = userPrompt.toLowerCase();
		if (prompt.includes("hi") || prompt.includes("hello") || prompt.includes("hey")) {
			return "Hello! I am Aria, a helpful university receptionist. How can I assist you with your campus questions today?";
		}
		if (prompt.includes("admission") || prompt.includes("deadline")) {
			return "The deadline for Fall admissions is August 1st. Please make sure to submit your transcript and essays before then!";
		}
		if (prompt.includes("scholarship")) {
			return "We offer several merit-based scholarships. The application portal opens next week, and the priority deadline is March 15th.";
		}
		if (prompt.includes("visa") || prompt.includes("support")) {
			return "For international students, our Global Services office provides complete F-1 visa support. I can route you to their document checklist.";
		}
		if (prompt.includes("hostel") || prompt.includes("housing")) {
			return "On-campus hostel allocation is first-come, first-served. Once you accept your admission offer, you can apply through the student portal.";
		}
		if (prompt.includes("human") || prompt.includes("speak to")) {
			return "Sure, let me transfer you to a human receptionist. Please hold for just a moment.";
		}
		return `I heard you say: "${userPrompt}". I am currently running in offline demo mode. Try asking about admissions, scholarships, visa support, or speaking to a human!`;
	}

	try {
		const response = await axios.post(
			url,
			{
				model: model,
				messages: [
					{
						role: "system",
						content: "You are Aria, a helpful university AI receptionist. Keep your answers brief, warm, and highly conversational.",
					},
					{ role: "user", content: userPrompt },
				],
			},
			{
				httpsAgent,
				headers: {
					Authorization: `Bearer ${apiKey}`,
					"Content-Type": "application/json",
				},
			},
		);

		return (
			response.data?.choices?.[0]?.message?.content ||
			"I heard you, but my brain stalled."
		);
	} catch (error) {
		return "Sorry, I am having trouble connecting to my core processor right now.";
	}
}
