import { configureStore } from '@reduxjs/toolkit'
import userReducer from './userSlice'
import chatReducer from './chatSlice'

const STORAGE_KEY = 'qdev.user'

// Restore the logged-in user (never the password) so a page refresh keeps you signed in.
function loadUser() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY))
  } catch {
    return null
  }
}

export const store = configureStore({
  reducer: { user: userReducer, chat: chatReducer },
  preloadedState: { user: { user: loadUser(), status: 'idle', error: null } },
})

let lastUser = store.getState().user.user
store.subscribe(() => {
  const user = store.getState().user.user
  if (user === lastUser) return
  lastUser = user
  if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user))
  else localStorage.removeItem(STORAGE_KEY)
})
