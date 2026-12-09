"""Gemini text-to-speech provider tests (no network)."""

import base64
from unittest import mock

from django.test import SimpleTestCase, override_settings

from apps.ai import providers
from apps.ai.errors import ProviderUnavailable


class FakeResponse:
    def __init__(self, body):
        self._body = body

    def json(self):
        return self._body


def tts_body(inline):
    return {"candidates": [{"content": {"parts": [{"inlineData": inline}]}}]}


class NormaliseSpeechTests(SimpleTestCase):
    def test_raw_pcm_is_wrapped_in_a_wav_container(self):
        raw = b"\x00\x01" * 200
        encoded = base64.b64encode(raw).decode("ascii")

        audio, mime = providers._normalise_speech(
            encoded, "audio/L16;codec=pcm;rate=24000"
        )

        self.assertEqual(mime, "audio/wav")
        wav = base64.b64decode(audio)
        self.assertEqual(wav[:4], b"RIFF")
        self.assertEqual(wav[8:12], b"WAVE")
        self.assertGreater(len(wav), len(raw))

    def test_wav_is_returned_unchanged(self):
        encoded = base64.b64encode(b"RIFF\x00\x00\x00\x00WAVE").decode("ascii")

        audio, mime = providers._normalise_speech(encoded, "audio/wav")

        self.assertEqual(audio, encoded)
        self.assertEqual(mime, "audio/wav")


@override_settings(
    AI_PROVIDER="gemini",
    AI_API_KEY="test-key",
    AI_TTS_MODEL="gemini-3.8-flash-lite-tts",
    AI_TTS_VOICE="Kore",
)
class GeminiSpeechFallbackTests(SimpleTestCase):
    def test_falls_back_when_the_configured_model_is_rate_limited(self):
        calls = []

        def fake_post(url, **kwargs):
            calls.append(url)
            if "gemini-3.8-flash-lite-tts" in url:
                raise ProviderUnavailable("AI provider rate limit reached; try again shortly")
            inline = {"mimeType": "audio/wav", "data": base64.b64encode(b"RIFF").decode()}
            return FakeResponse(tts_body(inline))

        with mock.patch("apps.ai.providers._post", side_effect=fake_post):
            audio, mime = providers.synthesize("Hello")

        self.assertEqual(mime, "audio/wav")
        self.assertEqual(audio, base64.b64encode(b"RIFF").decode())
        self.assertTrue(any("gemini-3.8-flash-tts" in url for url in calls))

    def test_a_rejected_key_is_not_retried(self):
        def fake_post(url, **kwargs):
            raise ProviderUnavailable("AI provider rejected the configured API key")

        with mock.patch("apps.ai.providers._post", side_effect=fake_post) as post:
            with self.assertRaises(ProviderUnavailable):
                providers.synthesize("Hello")

        self.assertEqual(post.call_count, 1)

    def test_pcm_from_a_fallback_model_is_wrapped_as_wav(self):
        def fake_post(url, **kwargs):
            if "gemini-3.8-flash-lite-tts" in url:
                raise ProviderUnavailable("AI provider returned HTTP 429")
            raw = b"\x00\x00" * 64
            inline = {
                "mimeType": "audio/L16;codec=pcm;rate=24000",
                "data": base64.b64encode(raw).decode(),
            }
            return FakeResponse(tts_body(inline))

        with mock.patch("apps.ai.providers._post", side_effect=fake_post):
            audio, mime = providers.synthesize("Hello")

        self.assertEqual(mime, "audio/wav")
        self.assertEqual(base64.b64decode(audio)[:4], b"RIFF")
