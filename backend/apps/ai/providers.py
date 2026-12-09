"""External AI chat-completion providers.

The rest of the system talks to `chat()` in this module, never to a vendor
SDK. Each provider here returns a plain string from a prompt/messages list.

Supported providers (from AI_PROVIDER env var):
  - "openai":   OpenAI-compatible /v1/chat/completions endpoint
                (works with OpenAI, Groq, OpenRouter, Ollama, LM Studio...)
  - "gemini":   Google AI Studio REST API (generativelanguage.googleapis.com)

If no provider/key is configured, `chat()` raises ProviderUnavailable; callers
may catch it and fall back to deterministic offline logic.
"""

import base64
import io
import json
import wave

import httpx

from django.conf import settings

from .errors import AiParseError, ProviderUnavailable

# Dedicated Gemini TTS models, in fallback order. Some are only available on a
# paid tier or have a tiny free quota, so the configured model is tried first
# and these are used if it fails.
_TTS_FALLBACK_MODELS = ("gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts")


def _pcm_params(mime):
    """Sample rate and channel count from a Gemini PCM mime type."""
    rate = 24000
    channels = 1
    for chunk in str(mime or "").lower().replace(" ", "").split(";"):
        if chunk.startswith("rate="):
            try:
                rate = int(chunk.split("=", 1)[1])
            except ValueError:
                pass
        elif chunk.startswith("channels="):
            try:
                channels = int(chunk.split("=", 1)[1])
            except ValueError:
                pass
    return rate, channels


def _is_raw_pcm(mime):
    low = str(mime or "").lower()
    return "l16" in low or "pcm" in low


def _normalise_speech(audio_b64, mime):
    """Return browser-playable audio.

    Gemini returns WAV from some TTS models but raw 16-bit PCM from others
    (e.g. ``audio/L16;codec=pcm;rate=24000``). A browser cannot play a bare PCM
    data URL, so wrap it in a WAV container; leave anything else untouched.
    """
    if not _is_raw_pcm(mime):
        return audio_b64, mime or "audio/wav"
    try:
        raw = base64.b64decode(audio_b64)
    except (TypeError, ValueError):
        return audio_b64, mime or "audio/wav"
    if raw[:4] == b"RIFF":
        return audio_b64, "audio/wav"
    rate, channels = _pcm_params(mime)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(raw)
    return base64.b64encode(buffer.getvalue()).decode("ascii"), "audio/wav"


def _post(url, **kwargs):
    """POST to the provider, converting transport/credential failures into a
    typed error so no HTTP detail, key or traceback reaches feature code."""
    try:
        resp = httpx.post(url, **kwargs)
        resp.raise_for_status()
        return resp
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            raise ProviderUnavailable("AI provider rejected the configured API key")
        if status == 429:
            raise ProviderUnavailable("AI provider rate limit reached; try again shortly")
        raise ProviderUnavailable(f"AI provider returned HTTP {status}")
    except httpx.HTTPError as exc:
        raise ProviderUnavailable(f"AI provider unreachable ({exc.__class__.__name__})")



class _Client:
    """Reads provider configuration from settings on every instantiation.

    Configuration is resolved lazily (per call) rather than at import time so a
    changed environment or an overridden setting is always honoured, and so the
    key never lives longer than a single request.
    """

    def __init__(self):
        self.provider = (settings.AI_PROVIDER or "").lower()
        self.key = settings.AI_API_KEY
        self.base_url = (settings.AI_BASE_URL or "").rstrip("/")
        self.model = settings.AI_MODEL

    def chat(self, messages, *, json_mode=False, temperature=0.4, timeout=60.0):
        if not self.provider or not self.key:
            raise ProviderUnavailable("AI_PROVIDER / AI_API_KEY not configured")
        if self.provider == "openai":
            return self._openai_chat(messages, json_mode=json_mode, temperature=temperature, timeout=timeout)
        if self.provider == "gemini":
            return self._gemini_chat(messages, json_mode=json_mode, temperature=temperature, timeout=timeout)
        raise ProviderUnavailable(f"Unsupported AI_PROVIDER: {self.provider}")

    def transcribe_audio(self, audio_bytes, mime_type, prompt, *, timeout=120.0):
        """Transcribe raw audio with the provider's multimodal endpoint.

        Only Gemini exposes inline audio through the configured REST API; the
        OpenAI-compatible chat endpoint cannot accept audio this way, so callers
        get a typed error instead of a silent wrong result.
        """
        if not self.provider or not self.key:
            raise ProviderUnavailable("AI_PROVIDER / AI_API_KEY not configured")
        if self.provider != "gemini":
            raise ProviderUnavailable("Audio transcription requires AI_PROVIDER=gemini")
        return self._gemini_transcribe(audio_bytes, mime_type, prompt, timeout=timeout)

    def synthesize_speech(self, text, *, timeout=60.0):
        """Turn text into natural speech -> ``(base64_audio, mime_type)``.

        Uses the dedicated Gemini TTS model (not the chat model) so the mock
        interviewer sounds human. Only Gemini is supported; callers fall back to
        the browser's speechSynthesis when this raises.
        """
        if not self.provider or not self.key:
            raise ProviderUnavailable("AI_PROVIDER / AI_API_KEY not configured")
        if self.provider != "gemini":
            raise ProviderUnavailable("Speech synthesis requires AI_PROVIDER=gemini")
        return self._gemini_speech(text, timeout=timeout)


    # ------------------------------------------------------------------
    def _openai_chat(self, messages, *, json_mode, temperature, timeout):
        url = f"{self.base_url or 'https://api.openai.com/v1'}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {self.key}"}
        resp = _post(url, json=payload, headers=headers, timeout=timeout)
        try:
            return resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderUnavailable("AI provider returned an unexpected response shape")

    def _gemini_chat(self, messages, *, json_mode, temperature, timeout):
        # Send the key as a header, never in the URL: query strings end up in
        # proxy/access logs. Newer auth keys (AQ...) also require this form.
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
            ":generateContent"
        )
        # Gemini has no "system" role: system prompts belong in systemInstruction
        # and the conversation alternates user/model. Mapping a system message to
        # "model" (as the old code did) told the model it had already said the
        # instructions, which weakened every prompt.
        system_parts = [
            m["content"] for m in messages
            if m.get("role") == "system" and m.get("content")
        ]
        contents = [
            {
                "role": "user" if m.get("role") == "user" else "model",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in messages
            if m.get("role") != "system"
        ]
        payload = {"contents": contents,
                   "generationConfig": {"temperature": temperature}}
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
        if json_mode:
            # Ask Gemini for raw JSON instead of prose that has to be salvaged.
            payload["generationConfig"]["responseMimeType"] = "application/json"
        resp = _post(
            url,
            json=payload,
            headers={"x-goog-api-key": self.key},
            timeout=timeout,
        )
        try:
            body = resp.json()
            text = body["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderUnavailable("Gemini returned no content")
        # Strip markdown code fences that Gemini sometimes wraps JSON in.
        stripped = text.strip()
        if stripped.startswith("```"):
            stripped = stripped.split("\n", 1)[-1].strip()
            if stripped.endswith("```"):
                stripped = stripped[:-3].strip()
            text = stripped
        return text

    def _gemini_transcribe(self, audio_bytes, mime_type, prompt, *, timeout):
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
            ":generateContent"
        )
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {
                            "inlineData": {
                                "mimeType": mime_type,
                                "data": base64.b64encode(audio_bytes).decode("ascii"),
                            }
                        },
                    ],
                }
            ],
            "generationConfig": {"temperature": 0},
        }
        resp = _post(
            url,
            json=payload,
            headers={"x-goog-api-key": self.key},
            timeout=timeout,
        )
        try:
            body = resp.json()
            parts = body["candidates"][0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts)
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderUnavailable("Gemini returned no transcription")
        return text.strip()

    def _gemini_speech(self, text, *, timeout):
        """Speak ``text`` with a Gemini TTS model -> ``(base64, mime)``.

        Gemini TTS models are not interchangeable: some are unavailable on the
        free tier (HTTP 429) and some return raw PCM instead of WAV. Try the
        configured model first, then known-good fallbacks, and hand back audio
        the browser can actually play.
        """
        voice = settings.AI_TTS_VOICE or "Kore"
        candidates = []
        for model in (settings.AI_TTS_MODEL, *_TTS_FALLBACK_MODELS):
            if model and model not in candidates:
                candidates.append(model)

        last_error = None
        for model in candidates:
            try:
                audio, mime = self._gemini_tts_call(model, voice, text, timeout=timeout)
            except ProviderUnavailable as exc:
                # A rejected key fails every model, so do not hammer the API.
                if "API key" in str(exc):
                    raise
                last_error = exc
                continue
            return _normalise_speech(audio, mime)
        raise last_error or ProviderUnavailable("Gemini returned no speech")

    def _gemini_tts_call(self, model, voice, text, *, timeout):
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
            ":generateContent"
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice}
                    }
                },
            },
        }
        resp = _post(
            url,
            json=payload,
            headers={"x-goog-api-key": self.key},
            timeout=timeout,
        )
        try:
            body = resp.json()
            parts = body["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderUnavailable("Gemini returned no speech")
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data") or {}
            data = inline.get("data")
            if data:
                mime = (
                    inline.get("mimeType")
                    or inline.get("mime_type")
                    or "audio/wav"
                )
                return data, mime
        raise ProviderUnavailable("Gemini returned no speech")


def _client():
    """Build a client from the current settings (never cached)."""
    return _Client()


def chat(messages, **kwargs):
    return _client().chat(messages, **kwargs)


def transcribe(audio_bytes, mime_type, prompt, *, timeout=120.0):
    return _client().transcribe_audio(
        audio_bytes, mime_type, prompt, timeout=timeout
    )


def synthesize(text, *, timeout=60.0):
    return _client().synthesize_speech(text, timeout=timeout)


def chat_json(messages, *, temperature=0.4, timeout=60.0):
    """Run a chat completion and parse the response as JSON."""
    raw = _client().chat(messages, json_mode=True, temperature=temperature, timeout=timeout)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except json.JSONDecodeError:
                pass
        raise AiParseError(f"AI returned invalid JSON: {raw[:200]}")


def is_configured():
    client = _client()
    return bool(client.provider and client.key)


def provider_name():
    return _client().provider or "offline"
