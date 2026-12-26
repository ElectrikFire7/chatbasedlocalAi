import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { loadSessions } from '../store/chatSlice'
import Sidebar from './Sidebar'
import ChatWindow from './ChatWindow'

export default function Home() {
  const dispatch = useDispatch()
  const userId = useSelector((s) => s.user.user.userId)
  const [sidebarOpen, setSidebarOpen] = useState(false) // collapsed by default

  useEffect(() => {
    dispatch(loadSessions(userId))
  }, [dispatch, userId])

  return (
    <div className={sidebarOpen ? 'home sidebar-open' : 'home'}>
      <Sidebar onNavigate={() => setSidebarOpen(false)} />
      <div className="backdrop" onClick={() => setSidebarOpen(false)} />
      <ChatWindow onToggleSidebar={() => setSidebarOpen((o) => !o)} />
    </div>
  )
}
