import { useDispatch, useSelector } from 'react-redux'
import { newChat, openSession, removeSession } from '../store/chatSlice'
import { deleteSession as deleteApi } from '../api'
import { logout } from '../store/userSlice'

// On phones the sidebar is an overlay drawer, so close it after picking something.
const isPhone = () => window.matchMedia('(max-width: 768px)').matches

export default function Sidebar({ onNavigate }) {
  const done = () => isPhone() && onNavigate()
  const dispatch = useDispatch()
  const user = useSelector((s) => s.user.user)
  const { sessions, activeSessionId } = useSelector((s) => s.chat)

  return (
    <aside className="sidebar">
      <button className="new-chat" onClick={() => {
          dispatch(newChat())
          done()
        }}>
        + New chat
      </button>
      <ul className="session-list">
        {sessions.map((s) => (
          <li key={s.chatSessionId}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <button
                className={s.chatSessionId === activeSessionId ? 'session active' : 'session'}
                title={s.name}
                onClick={() => {
                  dispatch(openSession({ userId: user.userId, chatSessionId: s.chatSessionId }))
                  done()
                }}
              >
                {s.name}
              </button>
              <button
                className="delete-session"
                title="Delete this chat"
                style={{ background: 'none', border: 'none', color: '#ff4444', cursor: 'pointer', fontSize: '18px', padding: '0' }}
                onClick={async () => {
                  if (!confirm('Delete this chat session?')) return
                  
                  try {
                    await deleteApi(s.chatSessionId)
                    
                    // Remove from local state and update UI immediately
                    dispatch(removeSession(s.chatSessionId))
                    if (s.chatSessionId === activeSessionId) dispatch(newChat())
                    
                    console.log(`Deleted session: ${s.name}`)
                  } catch (error) {
                    console.error('Error deleting session:', error)
                  }
                }}
              >
                &times;
              </button>
            </div>
          </li>
        ))}
        {sessions.length === 0 && <li className="empty">No chats yet</li>}
      </ul>
      <div className="sidebar-footer">
        <span title={user.emailId}>{user.username}</span>
        <button className="link" onClick={() => dispatch(logout())}>
          Log out
        </button>
      </div>
    </aside>
  )
}

