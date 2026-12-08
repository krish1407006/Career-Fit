import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { synthesizeInterviewSpeech } from '../api/interviews'
import { useSpeechSynthesis } from './useSpeechSynthesis'

/**
 * Interviewer voice with a natural neural voice and a safe fallback.
 *
 * The backend returns Gemini TTS audio (a WAV) as base64. Playing that gives a
 * human-sounding interviewer rather than the browser's robotic voice. If the
 * server is unavailable the browser `speechSynthesis` voice is used instead, so
 * the interview never goes silent just because the AI voice failed.
 *
 * It mirrors the small surface `useSpeechSynthesis` exposed (`speak`, `cancel`,
 * `speaking`, `muted`, `toggleMute`, `supported`), so the panel stays unchanged.
 */

const decodeBase64 = (value) => {
  const binary = window.atob(value)
  const length = binary.length
  const bytes = new Uint8Array(length)
  for (let i = 0; i < length; i += 1) bytes[i] = binary.charCodeAt(i)
  return bytes
}

export function useInterviewVoice() {
  const browser = useSpeechSynthesis()
  const { speak: speakBrowser, cancel: cancelBrowser } = browser
  const [speaking, setSpeaking] = useState(false)
  const [muted, setMuted] = useState(false)
  // True while the current utterance is the natural Gemini voice rather than
  // the browser fallback. Exposed so the UI can label which voice is in use.
  const [natural, setNatural] = useState(false)
  const audioRef = useRef(null)
  const urlRef = useRef('')
  const timerRef = useRef(null)
  const seqRef = useRef(0)
  // question text -> synthesized audio, so "Repeat question" is instant.
  const cacheRef = useRef(new Map())
  // question text -> in-flight request, so a StrictMode remount (or a quick
  // repeat) does not fire a second identical provider call.
  const inflightRef = useRef(new Map())

  const teardown = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current)
      timerRef.current = null
    }
    const audio = audioRef.current
    audioRef.current = null
    if (audio) {
      audio.onended = null
      audio.onerror = null
      try {
        audio.pause()
      } catch {
        // Already stopped.
      }
      try {
        audio.removeAttribute('src')
        audio.load?.()
      } catch {
        // Nothing to release.
      }
    }
    if (urlRef.current) {
      try {
        URL.revokeObjectURL(urlRef.current)
      } catch {
        // Already revoked.
      }
      urlRef.current = ''
    }
  }, [])

  const cancel = useCallback(() => {
    seqRef.current += 1
    teardown()
    cancelBrowser()
    setSpeaking(false)
  }, [cancelBrowser, teardown])

  // Stop any audio if the panel unmounts mid-sentence.
  useEffect(
    () => () => {
      seqRef.current += 1
      teardown()
      cancelBrowser()
    },
    [cancelBrowser, teardown],
  )

  const speak = useCallback(
    (text) =>
      new Promise((resolve) => {
        const content = String(text || '').trim()
        if (!content || muted) {
          setSpeaking(false)
          resolve(false)
          return
        }

        const seq = ++seqRef.current
        teardown()
        cancelBrowser()
        setSpeaking(true)

        let settled = false
        const settle = (spoke) => {
          if (settled) return
          settled = true
          if (seq !== seqRef.current) return
          setSpeaking(false)
          resolve(spoke)
        }

        const fallback = () => {
          if (seq !== seqRef.current) return
          teardown()
          setNatural(false)
          speakBrowser(content).then((spoke) => {
            if (seq !== seqRef.current) return
            settle(spoke)
          })
        }

        const play = (data) => {
          const encoded = data?.audio
          if (!encoded) {
            fallback()
            return
          }
          try {
            const blob = new Blob([decodeBase64(encoded)], {
              type: data.mime || 'audio/wav',
            })
            const url = URL.createObjectURL(blob)
            urlRef.current = url
            const audio = new Audio(url)
            audioRef.current = audio
            audio.onended = () => {
              teardown()
              settle(true)
            }
            audio.onerror = () => fallback()
            // Watchdog: if playback never reports end, hand the turn over.
            const words = content.split(/\s+/).length
            timerRef.current = setTimeout(
              () => {
                if (audioRef.current === audio) {
                  teardown()
                  settle(true)
                }
              },
              Math.max(8000, words * 520 + 5000),
            )
            setNatural(true)
            const played = audio.play()
            if (played && typeof played.catch === 'function') {
              played.catch(() => {
                if (seq !== seqRef.current) return
                fallback()
              })
            }
          } catch {
            fallback()
          }
        }

        // Reuse the synthesized audio when the student presses "Repeat", so a
        // replay is instant and costs no extra provider call.
        const cached = cacheRef.current.get(content)
        if (cached) {
          play(cached)
          return
        }

        let request = inflightRef.current.get(content)
        if (!request) {
          request = synthesizeInterviewSpeech(content)
          inflightRef.current.set(content, request)
          request
            .then((data) => {
              if (data?.audio) cacheRef.current.set(content, data)
            })
            .catch(() => {})
            .finally(() => inflightRef.current.delete(content))
        }
        request
          .then((data) => {
            if (seq !== seqRef.current) return
            play(data)
          })
          .catch(() => {
            if (seq === seqRef.current) fallback()
          })
      }),
    [cancelBrowser, muted, speakBrowser, teardown],
  )

  const toggleMute = useCallback(() => {
    setMuted((previous) => {
      const next = !previous
      if (next) {
        seqRef.current += 1
        teardown()
        cancelBrowser()
        setSpeaking(false)
      }
      return next
    })
  }, [cancelBrowser, teardown])

  return useMemo(
    () => ({
      // The server voice may work even when the browser has no speechSynthesis.
      supported: true,
      speaking,
      muted,
      natural,
      voice: null,
      speak,
      cancel,
      toggleMute,
    }),
    [speaking, muted, natural, speak, cancel, toggleMute],
  )
}

export default useInterviewVoice
