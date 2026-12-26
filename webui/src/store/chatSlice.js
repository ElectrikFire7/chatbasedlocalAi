import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import * as api from '../api'
import { logout } from './userSlice'

export const loadSessions = createAsyncThunk('chat/loadSessions', (userId) =>
  api.fetchSessions(userId),
)

export const MAX_FILES = 5
const MAX_FILE_BYTES = 10 * 1024 * 1024

export const loadFiles = createAsyncThunk('chat/loadFiles', async ({ userId, chatSessionId }) => ({
  chatSessionId,
  files: await api.fetchFiles(userId, chatSessionId),
}))

export const openSession = createAsyncThunk(
  'chat/openSession',
  async ({ userId, chatSessionId }, { dispatch }) => {
    dispatch(loadFiles({ userId, chatSessionId }))
    return { chatSessionId, messages: await api.fetchMessages(userId, chatSessionId) }
  },
)

export const attachFiles = createAsyncThunk(
  'chat/attachFiles',
  async ({ userId, files }, { dispatch, getState }) => {
    const { pending, uploading } = getState().chat
    // uploading already counts this batch, so take it off before working out the room left
    const room = MAX_FILES - pending.length - (uploading - files.length)
    const problems = []
    if (files.length > room) problems.push(`You can attach up to ${MAX_FILES} files per message.`)
    for (const [i, file] of files.entries()) {
      let uploaded = null
      if (i < room) {
        if (file.size > MAX_FILE_BYTES) {
          problems.push(`${file.name}: files can be at most 10 MB.`)
        } else {
          try {
            uploaded = await api.uploadFile(userId, file)
          } catch (e) {
            problems.push(`${file.name}: ${e.message}`)
          }
        }
      }
      dispatch(chatSlice.actions.uploadDone(uploaded))
    }
    if (problems.length) throw new Error(problems.join(' '))
  },
)

// Permanently deletes a file, whether or not it has been sent.
export const removeFile = createAsyncThunk(
  'chat/removeFile',
  async ({ userId, attachmentId }, { dispatch, getState }) => {
    await api.deleteFile(userId, attachmentId)
    dispatch(chatSlice.actions.fileRemoved(attachmentId))
    const { activeSessionId } = getState().chat
    if (activeSessionId) dispatch(loadFiles({ userId, chatSessionId: activeSessionId }))
  },
)

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ userId, chatSessionId, prompt, files }, { dispatch }) => {
    const ids = files.map((f) => f.attachmentId)
    const res = await api.sendPrompt(userId, chatSessionId, prompt, ids)
    if (!chatSessionId) dispatch(loadSessions(userId)) // a new session was created
    dispatch(loadFiles({ userId, chatSessionId: res.chatSessionId }))
    return res
  },
)

const initialState = {
  sessions: [], // [{ chatSessionId, name }]
  activeSessionId: null, // null => a new, not yet created chat
  messages: [], // [{ query, reply, pending?, error? }]
  sending: false,
  error: null,
  files: [], // files already sent in the active chat
  pending: [], // uploaded, to be sent with the next message
  uploading: 0,
  fileError: null,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    newChat: (state, action) => {
      state.activeSessionId = null
      state.messages = []
      state.files = []
      state.error = null
      state.fileError = null
    },
    uploadDone: (state, action) => {
      state.uploading = Math.max(0, state.uploading - 1)
      if (action.payload) state.pending.push(action.payload)
    },
    fileRemoved: (state, action) => {
      state.pending = state.pending.filter((f) => f.attachmentId !== action.payload)
      state.files = state.files.filter((f) => f.attachmentId !== action.payload)
    },
    setSessions: (state, action) => {
      state.sessions = action.payload
    },
    removeSession: (state, action) => {
      state.sessions = state.sessions.filter(s => s.chatSessionId !== action.payload)
    }
  },
  extraReducers: (builder) => {
    builder
      .addCase(logout, () => initialState)
      .addCase(loadSessions.fulfilled, (state, action) => {
        state.sessions = action.payload
      })
      .addCase(openSession.pending, (state, action) => {
        state.activeSessionId = action.meta.arg.chatSessionId
        state.messages = []
        state.files = []
        state.error = null
        state.fileError = null
      })
      .addCase(loadFiles.fulfilled, (state, action) => {
        if (state.activeSessionId === action.payload.chatSessionId) state.files = action.payload.files
      })
      .addCase(attachFiles.pending, (state, action) => {
        state.uploading += action.meta.arg.files.length
        state.fileError = null
      })
      .addCase(attachFiles.rejected, (state, action) => {
        state.fileError = action.error.message
      })
      .addCase(removeFile.rejected, (state, action) => {
        state.fileError = action.error.message
      })
      .addCase(openSession.fulfilled, (state, action) => {
        if (state.activeSessionId === action.payload.chatSessionId) {
          state.messages = action.payload.messages
        }
      })
      .addCase(openSession.rejected, (state, action) => {
        state.error = action.error.message
      })
      .addCase(sendMessage.pending, (state, action) => {
        state.sending = true
        state.error = null
        state.fileError = null
        const sent = action.meta.arg.files.map((f) => f.attachmentId)
        state.pending = state.pending.filter((f) => !sent.includes(f.attachmentId))
        state.messages.push({ query: action.meta.arg.prompt, reply: null, pending: true })
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false
        const last = state.messages[state.messages.length - 1]
        last.reply = action.payload.reply
        last.pending = false
        state.activeSessionId = action.payload.chatSessionId
        const s = state.sessions.find((x) => x.chatSessionId === action.payload.chatSessionId)
        if (s) s.qrCount = action.payload.chatIndex
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false
        const last = state.messages[state.messages.length - 1]
        last.pending = false
        last.error = action.error.message
        state.pending.unshift(...action.meta.arg.files) // still unsent, so offer them again
      })
  },
})

export const { newChat, setSessions, removeSession } = chatSlice.actions
export default chatSlice.reducer
