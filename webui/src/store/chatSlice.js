import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import * as api from '../api'
import { logout } from './userSlice'

export const loadSessions = createAsyncThunk('chat/loadSessions', (userId) =>
  api.fetchSessions(userId),
)

export const openSession = createAsyncThunk('chat/openSession', async ({ userId, chatSessionId }) => ({
  chatSessionId,
  messages: await api.fetchMessages(userId, chatSessionId),
}))

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ userId, chatSessionId, prompt }, { dispatch }) => {
    const res = await api.sendPrompt(userId, chatSessionId, prompt)
    if (!chatSessionId) dispatch(loadSessions(userId)) // a new session was created
    return res
  },
)

const initialState = {
  sessions: [], // [{ chatSessionId, name }]
  activeSessionId: null, // null => a new, not yet created chat
  messages: [], // [{ query, reply, pending?, error? }]
  sending: false,
  error: null,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    newChat: (state, action) => {
      state.activeSessionId = null
      state.messages = []
      state.error = null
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
        state.error = null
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
      })
  },
})

export const { newChat, setSessions } = chatSlice.actions
export default chatSlice.reducer
