import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { loadSessions } from '../store/chatSlice'
import FilesPanel from './FilesPanel'
import Sidebar from './Sidebar'
import ChatWindow from './ChatWindow'

export default function Home() {
  const dispatch = useDispatch()
  const userId = useSelector((s) => s.user.user.userId)
  const [sidebarOpen, setSidebarOpen] = useState(false) // collapsed by default

  // open beside the chat on wide screens; a drawer you open yourself on phones
  const [filesOpen, setFilesOpen] = useState(() => !window.matchMedia('(max-width: 768px)').matches)
  const fileCount = useSelector((s) => s.chat.files.length + s.chat.pending.length)

  useEffect(() => {
    dispatch(loadSessions(userId))
  }, [dispatch, userId])

  return (
    <div className={sidebarOpen ? 'home sidebar-open' : 'home'}>
      <Sidebar onNavigate={() => setSidebarOpen(false)} />
      <div className="backdrop" onClick={() => setSidebarOpen(false)} />
      <ChatWindow
        onToggleSidebar={() => setSidebarOpen((o) => !o)}
        fileCount={fileCount}
        onToggleFiles={() => setFilesOpen((o) => !o)}
      />
      {filesOpen && fileCount > 0 && <FilesPanel onClose={() => setFilesOpen(false)} />}
    </div>
  )
}
