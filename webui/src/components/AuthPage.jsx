import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { clearAuthError, loginUser, signupUser } from '../store/userSlice'

export default function AuthPage() {
  const dispatch = useDispatch()
  const { status, error } = useSelector((s) => s.user)
  const [mode, setMode] = useState('login')
  const [username, setUsername] = useState('')
  const [emailId, setEmailId] = useState('')
  const [password, setPassword] = useState('')

  const isSignup = mode === 'signup'

  function submit(e) {
    e.preventDefault()
    dispatch(isSignup ? signupUser({ username, emailId, password }) : loginUser({ emailId, password }))
  }

  function switchMode() {
    dispatch(clearAuthError())
    setMode(isSignup ? 'login' : 'signup')
  }

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <h1>{isSignup ? 'Create account' : 'Sign in'}</h1>
        {isSignup && (
          <input
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        )}
        <input
          type="email"
          placeholder="Email"
          value={emailId}
          onChange={(e) => setEmailId(e.target.value)}
          required
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={status === 'loading'}>
          {status === 'loading' ? 'Please wait...' : isSignup ? 'Sign up' : 'Sign in'}
        </button>
        <p className="switch">
          {isSignup ? 'Already have an account?' : 'New here?'}{' '}
          <button type="button" className="link" onClick={switchMode}>
            {isSignup ? 'Sign in' : 'Create an account'}
          </button>
        </p>
      </form>
    </div>
  )
}
