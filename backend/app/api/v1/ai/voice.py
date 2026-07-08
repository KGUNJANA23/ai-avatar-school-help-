import os
import io
import logging
import httpx
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/stt")
async def speech_to_text(file: UploadFile = File(...), language: str = None):
    """
    POST /stt
    Transcribes uploaded audio files using Groq Whisper.
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        logger.error("GROQ_API_KEY is not configured.")
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not configured.")

    try:
        content = await file.read()
        async with httpx.AsyncClient() as client:
            files = {"file": (file.filename, content, file.content_type or "audio/wav")}
            data = {"model": "whisper-large-v3"}
            if language:
                # Map ISO code to two-letter code for Whisper (e.g. en-US -> en)
                two_letter = language.split("-")[0]
                data["language"] = two_letter
                
            headers = {"Authorization": f"Bearer {groq_api_key}"}

            response = await client.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                files=files,
                data=data,
                headers=headers,
                timeout=30.0
            )

            if response.status_code != 200:
                logger.error(f"Groq Whisper STT API returned error {response.status_code}: {response.text}")
                raise HTTPException(status_code=response.status_code, detail="Transcription service failed.")

            result = response.json()
            return {"text": result.get("text", "")}

    except Exception as e:
        logger.error(f"Error during STT audio processing: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription error: {str(e)}")


@router.post("/tts")
async def text_to_speech(text: str = Query(...), voice_id: str = "21m00Tcm4TlvDq8ikWAM"):
    """
    POST /tts
    Synthesizes speech audio from text using ElevenLabs.
    """
    elevenlabs_key = os.getenv("ELEVENLABS_API_KEY")
    if not elevenlabs_key:
        logger.warning("ELEVENLABS_API_KEY not configured. Falling back to native browser synthesis notification.")
        raise HTTPException(
            status_code=400,
            detail="ElevenLabs API Key not configured. Use browser SpeechSynthesis fallback."
        )

    try:
        async with httpx.AsyncClient() as client:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": elevenlabs_key,
                "Content-Type": "application/json"
            }
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75
                }
            }
            response = await client.post(url, json=data, headers=headers, timeout=30.0)

            if response.status_code != 200:
                logger.error(f"ElevenLabs TTS service returned code {response.status_code}: {response.text}")
                raise HTTPException(status_code=response.status_code, detail="TTS service failed.")

            return StreamingResponse(io.BytesIO(response.content), media_type="audio/mpeg")

    except Exception as e:
        logger.error(f"Error during TTS audio synthesis: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"TTS synthesis error: {str(e)}")


@router.get("/google-tts")
async def google_tts(text: str = Query(...), lang: str = Query("en")):
    """
    GET /google-tts
    Proxies Google Translate TTS to bypass browser CORS or agent restrictions.
    """
    try:
        async with httpx.AsyncClient() as client:
            url = "https://translate.google.com/translate_tts"
            params = {
                "ie": "UTF-8",
                "q": text,
                "tl": lang,
                "client": "tw-ob"
            }
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = await client.get(url, params=params, headers=headers, timeout=10.0)
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Google TTS failed")
            return StreamingResponse(io.BytesIO(response.content), media_type="audio/mpeg")
    except Exception as e:
        logger.error(f"Google TTS proxy error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
