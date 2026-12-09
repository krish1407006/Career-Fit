import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { apiError } from '../../api/client'
import { transcribeInterviewAudio } from '../../api/interviews'
import { useAudioInputs } from '../../hooks/useAudioInputs'
import { useAudioLevel } from '../../hooks/useAudioLevel'
import { useAudioRecorder } from '../../hooks/useAudioRecorder'
import { useInterviewVoice } from '../../hooks/useInterviewVoice'
import { useSpeechRecognition } from '../../hooks/useSpeechRecognition'
import {
  isUsableTranscript,
  makeClientToken,
  prefersServerTranscription,
  TTS_UNSUPPORTED_MESSAGE,
  UNSUPPORTED_MESSAGE,
} from '../../lib/speech'

/**
 * Real-time voice interview stage.
 *
 * Conversation state machine (the student can always see whose turn it is):
 *
 *   preparing -> ai_speaking -> awaiting_answer (your turn)
 *              -> listening -> processing -> evaluating -> next question -> ...
 *              -> completed
 *
 * Nothing records the microphone until the student presses the mic button, and
 * no answer is submitted without an explicit "Submit answer". The recorded
 * answer is sent once for AI transcription, which lets the student pick the
 * exact microphone and does not depend on the browser's flaky recogniser. The
 * backend never stores the audio; only the returned transcript is submitted.
 */

const STATE_LABEL = {
  preparing: 'Preparing interview',
  ai_speaking: 'AI is speaking',
  awaiting_answer: 'Your turn',
  listening: 'Listening',
  processing: 'Processing answer',
  evaluating: 'AI is evaluating',
  completed: 'Interview completed',
}

const scoreClass = (score) => (score >= 8 ? 'ok' : score >= 5 ? 'warn' : 'bad')

const FeedbackList = ({ items }) => {
  if (!items?.length) return null
  return (
    <ul className="report-list">
      {items.map((item, i) => <li key={i}>{item}</li>)}
    </ul>
  )
}

export default function VoiceInterviewPanel({ session, onAnswered, onCompleted, onEnd }) {
  const [stage, setStage] = useState('ai_speaking')
  const [question, setQuestion] = useState(session?.current_question?.content || '')
  const category = session?.current_question?.category || ''
  const [transcript, setTranscript] = useState('')
  const [typed, setTyped] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [questionNumber, setQuestionNumber] = useState(
    (session?.question_index || 0) + 1,
  )
  const [total, setTotal] = useState(session?.total_questions || 5)
  const [spokeCurrent, setSpokeCurrent] = useState(false)
  const [feedback, setFeedback] = useState(null)
  const [feedbackQuestion, setFeedbackQuestion] = useState('')
  const tokenRef = useRef('')
  // The question this panel is currently responsible for announcing. It is
  // cleared by the announce effect's cleanup, so StrictMode's mount-unmount-
  // mount cycle speaks the question again instead of leaving it cancelled.
  const spokenQuestionRef = useRef('')
  const speakSeqRef = useRef(0)

  const [inputId, setInputId] = useState(() => {
    try {
      return localStorage.getItem('careerai_mic') || ''
    } catch {
      return ''
    }
  })

  const tts = useInterviewVoice()
  const stt = useSpeechRecognition({
    onFinal: (text) => {
      setTranscript(text)
      setError('')
    },
  })
  const recorder = useAudioRecorder()
  const { devices: microphones, refresh: refreshMicrophones } = useAudioInputs()

  // The recogniser reports partial and final words while it is still open.
  // Mirror them into the editable transcript so the student sees progress
  // before the session ends, instead of an empty box while they speak.
  useEffect(() => {
    if (stt.transcript) setTranscript(stt.transcript)
  }, [stt.transcript])
  // Edge's in-page recognition often returns no results at all, so there the
  // panel records audio and lets the AI backend transcribe it instead.
  const serverVoice = prefersServerTranscription()
  const { cancel: cancelTts } = tts
  const { start: startListening, stop: stopListening, reset: resetListening, interim } = stt
  // Runs alongside recognition purely to drive the level bar. In server mode it
  // owns the same stream the recorder uses, so only one microphone is opened.
  const meter = useAudioLevel({ deviceId: inputId })
  const {
    start: startMeter,
    stop: stopMeter,
    barRef: meterBarRef,
    deviceLabel: micDevice,
    silent: micSilent,
  } = meter

  const recording = serverVoice ? recorder.recording : stt.listening
  // The gap between pressing Start and MediaRecorder actually running: keep the
  // button disabled so a double click cannot open two microphone streams.
  const startingMic = serverVoice && stage === 'listening' && !recorder.recording
  const voiceAvailable = serverVoice || (stt.supported && !stt.blocker)
  const ttsAvailable = tts.supported
  const voiceBlocker = voiceAvailable ? null : stt.blocker

  // The recogniser can end on its own: a silence timeout, a blocked microphone,
  // or a network error. When that happens the pill must hand the turn back and
  // the microphone must be released, otherwise the stage stays stuck on
  // "Listening" while the button already says "Start speaking".
  useEffect(() => {
    if (serverVoice || stt.listening) return
    setStage((current) => (current === 'listening' ? 'awaiting_answer' : current))
    stopMeter()
  }, [serverVoice, stt.listening, stopMeter])

  // A saved device can disappear (headset unplugged); fall back to the system
  // default instead of failing every getUserMedia call with an exact-device id.
  useEffect(() => {
    if (!inputId || microphones.length === 0) return
    if (!microphones.some((device) => device.deviceId === inputId)) setInputId('')
  }, [inputId, microphones])

  // Announce the current question, once per question. The cleanup belongs to
  // this effect (not a separate unmount effect): React runs setup -> cleanup ->
  // setup on StrictMode, and clearing the ref lets the second setup speak the
  // question instead of a stale cleanup cancelling it for good.
  useEffect(() => {
    if (!question) {
      // Nothing to read out: do not leave the student staring at "AI is speaking".
      setStage((current) => (current === 'ai_speaking' ? 'awaiting_answer' : current))
      return undefined
    }
    if (spokenQuestionRef.current === question) return undefined
    spokenQuestionRef.current = question
    const seq = ++speakSeqRef.current
    setStage('ai_speaking')
    tts.speak(question).then((spoke) => {
      if (seq !== speakSeqRef.current) return
      setSpokeCurrent(Boolean(spoke))
      setStage((current) => (current === 'ai_speaking' ? 'awaiting_answer' : current))
    })
    return () => {
      if (spokenQuestionRef.current !== question) return
      spokenQuestionRef.current = ''
      speakSeqRef.current += 1
      cancelTts()
    }
    // tts.speak identity changes when mute/voice changes; re-running on it would
    // restart the question, so it is intentionally not a dependency.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question, cancelTts])

  // A new question arrives: reset the answer surface.
  useEffect(() => {
    setTranscript('')
    setTyped('')
    setSpokeCurrent(false)
    resetListening()
    // Never leave the meter running into the next question.
    stopMeter()
    recorder.cancel()
    tokenRef.current = makeClientToken()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question])

  const answer = useMemo(
    () => (transcript.trim() ? transcript.trim() : typed.trim()),
    [transcript, typed],
  )

  const canSubmit = answer.length > 0 && !submitting && stage !== 'processing' && !recording

  const onMicChange = useCallback((event) => {
    const value = event.target.value
    setInputId(value)
    try {
      localStorage.setItem('careerai_mic', value)
    } catch {
      // Storage can be blocked; the selection still works for this session.
    }
  }, [])

  const onMic = useCallback(async () => {
    setError('')

    if (serverVoice) {
      if (recorder.recording) {
        const blob = await recorder.stop()
        stopMeter()
        if (!blob || blob.size === 0) {
          setStage('awaiting_answer')
          setError('No audio was recorded. Check the microphone and try again, or type your answer.')
          return
        }
        setStage('processing')
        try {
          const result = await transcribeInterviewAudio(blob)
          const text = String(result?.text || '').trim()
          if (!text) {
            setStage('awaiting_answer')
            setError('No speech was detected in that recording. Try again, or type your answer.')
            return
          }
          setTranscript(text)
          setStage('awaiting_answer')
        } catch (err) {
          setStage('awaiting_answer')
          setError(apiError(err, 'Could not transcribe your answer. Type it instead.'))
        }
        return
      }

      setStage('listening')
      const stream = await startMeter()
      refreshMicrophones()
      if (!stream || !recorder.start(stream)) {
        stopMeter()
        setStage('awaiting_answer')
        setError(
          'The microphone could not be started. Check Windows microphone settings and try again.',
        )
      }
      return
    }

    if (stt.listening) {
      stopListening()
      stopMeter()
      setStage('awaiting_answer')
      return
    }
    setStage('listening')
    // Ask for the microphone once, before recognition starts. On some Edge
    // builds two simultaneous getUserMedia requests race, and the recognition
    // one loses the permission prompt. The meter is still best effort: a
    // failure here must never block the answer.
    await startMeter()
    refreshMicrophones()
    startListening()
  }, [
    serverVoice,
    recorder,
    startMeter,
    stopMeter,
    refreshMicrophones,
    stt.listening,
    startListening,
    stopListening,
  ])

  const onSubmit = useCallback(async () => {
    if (!canSubmit) return
    const text = answer
    if (!isUsableTranscript(text, 2) && !typed.trim()) {
      setError('That answer is too short to evaluate. Add a little more detail, or type it instead.')
      return
    }
    setSubmitting(true)
    setError('')
    setStage('processing')
    stopListening()
    recorder.cancel()
    stopMeter()
    try {
      const res = await onAnswered(text, tokenRef.current)
      if (res?.completed) {
        setStage('completed')
        tts.cancel()
        onCompleted?.(res.report || null)
        return
      }
      setStage('evaluating')
      // Keep the AI's verdict visible while the next question is asked, so the
      // student sees whether the answer was right and what to fix.
      setFeedback(res?.evaluation || null)
      setFeedbackQuestion(question)
      setQuestionNumber((n) => n + 1)
      if (res?.total_questions) setTotal(res.total_questions)
      setQuestion(res?.next_question || '')
    } catch (err) {
      // The answer is already stored server-side, so the student can retry.
      setError(apiError(err, 'Could not submit your answer. Please try again.'))
      setStage('awaiting_answer')
    } finally {
      setSubmitting(false)
    }
  }, [answer, canSubmit, onAnswered, onCompleted, question, recorder, tts, typed, stopListening, stopMeter])

  const onRepeat = useCallback(() => {
    if (!question) return
    spokenQuestionRef.current = question
    const seq = ++speakSeqRef.current
    setStage('ai_speaking')
    tts.speak(question).then((spoke) => {
      if (seq !== speakSeqRef.current) return
      setSpokeCurrent(Boolean(spoke))
      setStage('awaiting_answer')
    })
  }, [question, tts])

  const position = session?.position || ''
  const done = stage === 'completed'

  return (
    <div className="voice-interview">
      <div className="page-head">
        <div>
          <h1>AI voice interview</h1>
          <p className="muted">
            {position} · Question {Math.min(questionNumber, total)} of {total}
            {category ? ` · ${category}` : ''}
          </p>
        </div>
        <button className="btn btn-ghost" onClick={onEnd}>End interview</button>
      </div>

      <div className={`voice-stage stage-${stage}`} role="status" aria-live="polite">
        <span className="voice-stage-dot" aria-hidden="true" />
        {STATE_LABEL[stage] || 'Your turn'}
        {stage === 'ai_speaking' && tts.speaking && ' 🔊'}
        {stage === 'listening' && ' 🎤'}
      </div>

      {!voiceAvailable && (
        <div className="alert warn">
          {voiceBlocker || UNSUPPORTED_MESSAGE}
        </div>
      )}
      {!ttsAvailable && tts.muted === false && (
        <div className="alert warn">{TTS_UNSUPPORTED_MESSAGE}</div>
      )}

      {error && <div className="alert error">{error}</div>}

       <div className="voice-panel interviewer">
        <div className={`ai-orb ${tts.speaking ? 'is-speaking' : ''}`} aria-hidden="true">
          <span className="ai-orb-ring" />
          <span className="ai-orb-core" />
        </div>
        <p className="voice-question">
          {question || 'No question is ready yet. End the interview or start a new one.'}
        </p>
        <div className="voice-controls">
          <button className="btn btn-ghost" onClick={onRepeat} disabled={!question || tts.muted}>
            🔁 Repeat question
          </button>
          <button
            className="btn btn-ghost"
            onClick={tts.toggleMute}
            aria-pressed={tts.muted}
            disabled={!ttsAvailable}
          >
            {tts.muted ? '🔇 Speaker muted' : '🔊 Speaker on'}
          </button>
          {!ttsAvailable && <span className="muted small">Speech synthesis unavailable</span>}
          {ttsAvailable && tts.natural && !tts.muted && (
            <span className="muted small">Natural AI voice</span>
          )}
        </div>
      </div>

      {feedback && !done && (
        <div className="voice-panel answer-feedback">
          <div className="page-head">
            <div>
              <p className="muted small">AI FEEDBACK ON YOUR LAST ANSWER</p>
              {feedbackQuestion && <p className="muted small">“{feedbackQuestion}”</p>}
            </div>
            {feedback.score !== null && feedback.score !== undefined && (
              <span className={`score-tag ${scoreClass(feedback.score)}`}>
                {feedback.score}/10
              </span>
            )}
          </div>
          {feedback.notice && <div className="alert warn">{feedback.notice}</div>}
          {feedback.technical_correctness && (
            <>
              <p className="muted small">Technical correctness</p>
              <p>{feedback.technical_correctness}</p>
            </>
          )}
          {feedback.feedback && <p className="summary">{feedback.feedback}</p>}
          {feedback.strengths?.length > 0 && (
            <>
              <p className="muted small">What worked</p>
              <FeedbackList items={feedback.strengths} />
            </>
          )}
          {feedback.improvements?.length > 0 && (
            <>
              <p className="muted small">What to improve</p>
              <FeedbackList items={feedback.improvements} />
            </>
          )}
        </div>
      )}

      {!done && question && (
        <div className="voice-panel student">
          <p className="muted small">YOUR TURN</p>
          <div className="voice-controls">
            <button
              className={`btn ${recording ? 'btn-danger' : 'btn-primary'} mic-btn`}
              onClick={onMic}
              disabled={
                !voiceAvailable ||
                submitting ||
                startingMic ||
                (serverVoice && stage === 'processing')
              }
            >
              {startingMic
                ? 'Starting microphone…'
                : recording
                  ? '⏹ Stop recording'
                  : '🎤 Start speaking'}
            </button>
            {recording && (
              <span className={meter.speaking ? 'voice-live' : 'muted small'}>
                {meter.speaking ? '🔊 Voice detected' : 'Recording…'}
              </span>
            )}
          </div>

          {serverVoice && (
            <>
              <label>
                Microphone
                <select value={inputId} onChange={onMicChange} disabled={recording}>
                  <option value="">System default</option>
                  {microphones.map((device, index) => (
                    <option key={device.deviceId || index} value={device.deviceId}>
                      {device.label || `Microphone ${index + 1}`}
                    </option>
                  ))}
                </select>
              </label>
              <p className="muted small">
                Your answer is recorded and transcribed by the AI. If the level bar stays
                flat, choose the microphone that is actually connected above — the system
                default is often a disconnected Bluetooth headset.
              </p>
            </>
          )}

          {/* Live input level. The bar is driven straight from the analyser so it
              stays smooth instead of re-rendering the interview 60 times a second. */}
          {meter.supported && (
            <div className="level-meter">
              <div className="level-meter-track">
                <div
                  className={`level-meter-fill${meter.speaking ? ' is-speaking' : ''}`}
                  ref={meterBarRef}
                />
              </div>
              <span className="muted small">
                {recording
                  ? meter.active
                    ? `Input level${micDevice ? ` — ${micDevice}` : ''} — speak to make it move`
                    : 'Starting microphone…'
                  : 'Input level idle'}
              </span>
            </div>
          )}
          {meter.error && <div className="alert warn">{meter.error}</div>}
          {micSilent && recording && (
            <div className="alert warn">
              No sound is reaching the browser. Choose a different microphone in the
              dropdown above, and check that it is connected and unmuted. You can also
              set it as the Windows default input (Settings → System → Sound → Input),
              then press Stop recording and try again.
            </div>
          )}

          {!serverVoice && stt.error && <div className="alert warn">{stt.error}</div>}
          {serverVoice && recorder.error && <div className="alert warn">{recorder.error}</div>}

          <label>
            Recognised transcript
            <textarea
              rows={3}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder={serverVoice
                ? 'Press Start speaking, then Stop recording, and the AI will transcribe your answer here.'
                : voiceAvailable
                  ? 'Your speech appears here while you talk. Review it before submitting.'
                  : 'Voice input is unavailable here. Type your answer below.'}
            />
          </label>
          {recording && (
            <p className="muted small">
              {serverVoice
                ? 'Recording… speak now, then press Stop recording to transcribe.'
                : interim
                  ? `Hearing: “${interim}”`
                  : 'Listening… speak now, then press Stop recording.'}
            </p>
          )}

          <label>
            Or type / edit your answer
            <textarea
              rows={3}
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              placeholder="Type your answer here…"
            />
          </label>

          <div className="voice-controls">
            <button className="btn btn-primary" onClick={onSubmit} disabled={!canSubmit}>
              {submitting ? 'Submitting…' : 'Submit answer'}
            </button>
            {submitting && <span className="muted small">Evaluating your answer…</span>}
            {spokeCurrent && !recording && !submitting && (
              <span className="muted small">You can answer now.</span>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export { STATE_LABEL }

