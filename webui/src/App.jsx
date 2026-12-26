import { useSelector } from 'react-redux'
import AuthPage from './components/AuthPage'
import Home from './components/Home'
import './App.css'

export default function App() {
  const user = useSelector((s) => s.user.user)
  return user ? <Home /> : <AuthPage />
}
