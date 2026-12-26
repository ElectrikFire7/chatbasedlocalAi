import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import * as api from '../api'

// The password is only ever sent to the API; it is never stored in redux.
// state.user.user is { userId, username, emailId } or null (null => show the auth page).

export const loginUser = createAsyncThunk('user/login', ({ emailId, password }) =>
  api.login(emailId, password),
)

export const signupUser = createAsyncThunk('user/signup', ({ username, emailId, password }) =>
  api.signup(username, emailId, password),
)

const userSlice = createSlice({
  name: 'user',
  initialState: { user: null, status: 'idle', error: null },
  reducers: {
    logout: (state) => {
      state.user = null
      state.status = 'idle'
      state.error = null
    },
    clearAuthError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    for (const thunk of [loginUser, signupUser]) {
      builder
        .addCase(thunk.pending, (state) => {
          state.status = 'loading'
          state.error = null
        })
        .addCase(thunk.fulfilled, (state, action) => {
          state.status = 'idle'
          state.user = action.payload
        })
        .addCase(thunk.rejected, (state, action) => {
          state.status = 'idle'
          state.error = action.error.message
        })
    }
  },
})

export const { logout, clearAuthError } = userSlice.actions
export default userSlice.reducer
