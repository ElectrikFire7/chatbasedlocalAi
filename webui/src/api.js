// Dev (vite on :5173) talks to the API on :8001; the production build is served by the API itself, so same-origin.
export const BASE_URL = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? 'http://127.0.0.1:8001' : '')

async function request(path, options) {
  let res
  try {
    res = await fetch(BASE_URL + path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error('Cannot reach the server')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    throw new Error(typeof detail === 'string' ? detail : 'Request failed')
  }
  return data
}

const post = (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) })

export const signup = (username, emailId, password) =>
  post('/auth/signup', { username, emailId, password })

export const login = (emailId, password) => post('/auth/login', { emailId, password })

export const fetchSessions = (userId) =>
  request(`/chat/sessions?userId=${encodeURIComponent(userId)}`)

export const fetchMessages = (userId, chatSessionId) =>
  request(`/chat/sessions/${chatSessionId}/messages?userId=${encodeURIComponent(userId)}`)

export const sendPrompt = (userId, chatSessionId, prompt, attachmentIds) =>
  post('/chat/prompt', { userId, chatSessionId, prompt, attachmentIds })

export const uploadFile = (userId, file) => {
  const body = new FormData()
  body.append('userId', userId)
  body.append('file', file)
  // no Content-Type: the browser sets it, with the multipart boundary
  return request('/chat/attachments', { method: 'POST', body, headers: {} })
}

export const fetchFiles = (userId, chatSessionId) =>
  request(
    `/chat/attachments?userId=${encodeURIComponent(userId)}&chatSessionId=${encodeURIComponent(chatSessionId)}`,
  )

export const deleteFile = (userId, attachmentId) =>
  request(`/chat/attachments/${encodeURIComponent(attachmentId)}?userId=${encodeURIComponent(userId)}`, {
    method: 'DELETE',
  })

export const deleteSession = (chatSessionId) =>
  request(`/chat/sessions/${encodeURIComponent(chatSessionId)}`, { method: 'DELETE' })
