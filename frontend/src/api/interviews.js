import client from './client'

export const startInterview = (payload) =>
  client.post('/interviews/start/', payload).then(({ data }) => data)

export const answerInterview = (sessionId, answer, clientToken = '') =>
  client
    .post(`/interviews/${sessionId}/answer/`, {
      answer,
      client_token: clientToken || undefined,
    })
    .then(({ data }) => data)

export const transcribeInterviewAudio = (blob) => {
  const form = new FormData()
  const type = blob.type || 'audio/webm'
  const ext = type.includes('ogg') ? 'ogg' : type.includes('mp4') ? 'm4a' : 'webm'
  form.append('audio', blob, `answer.${ext}`)
  // The client defaults to JSON. Axios converts a FormData body to JSON when it
  // sees that default, so the file never reaches Django. Requesting multipart
  // here makes axios keep the FormData; it then drops the header so the browser
  // can add the boundary itself.
  return client
    .post('/interviews/transcribe/', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    .then(({ data }) => data)
}

export const synthesizeInterviewSpeech = (text) =>
  client.post('/interviews/tts/', { text }).then(({ data }) => data)

export const fetchMyInterviews = () =>
  client.get('/interviews/mine/').then(({ data }) => data?.results ?? data)

export const fetchInterview = (sessionId) =>
  client.get(`/interviews/${sessionId}/`).then(({ data }) => data)

/** Resumable session, or null when the student has nothing in progress. */
export const fetchActiveInterview = () =>
  client.get('/interviews/active/').then(({ data }) => data).catch((error) => {
    if (error?.response?.status === 404) return null
    throw error
  })

export const completeInterview = (sessionId) =>
  client.post(`/interviews/${sessionId}/complete/`, {}).then(({ data }) => data)

export const cancelInterview = (sessionId) =>
  client.post(`/interviews/${sessionId}/cancel/`, {}).then(({ data }) => data)

export const fetchInterviewReport = (sessionId) =>
  client.get(`/interviews/${sessionId}/report/`).then(({ data }) => data)
