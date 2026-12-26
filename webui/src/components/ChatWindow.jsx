import { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { BASE_URL } from '../api'
import { attachFiles, sendMessage } from '../store/chatSlice'

// Only images the server signed are loaded; anything else shows as its description,
// so a reply can't make the browser send data to another site.
function SafeImage({ src, alt }) {
  if (!src?.startsWith('/image?')) return <span>{alt}</span>
  return <img src={BASE_URL + src} alt={alt} />
}

const markdownComponents = { img: SafeImage }

export default function ChatWindow({ onToggleSidebar, fileCount, onToggleFiles }) {
  const dispatch = useDispatch()
  const user = useSelector((s) => s.user.user)
  const { sessions, messages, activeSessionId, sending, error, pending, uploading, fileError } = useSelector(
    (s) => s.chat,
  )
  const fileInput = useRef(null)
  const title = sessions.find((s) => s.chatSessionId === activeSessionId)?.name ?? 'New chat'
  const [prompt, setPrompt] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function submit(e) {
    e.preventDefault()
    const text = prompt.trim()
    if (!text || sending || uploading) return
    setPrompt('')
    dispatch(sendMessage({ userId: user.userId, chatSessionId: activeSessionId, prompt: text, files: pending }))
  }

  function onFilesChosen(e) {
    const files = [...e.target.files]
    e.target.value = '' // so the same file can be chosen again
    if (files.length) dispatch(attachFiles({ userId: user.userId, files }))
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) submit(e)
  }

  return (
    <main className="chat">
      <header className="chat-header">
        <button className="menu" aria-label="Toggle chat list" onClick={onToggleSidebar}>
          &#9776;
        </button>
        <span className="chat-title">{title}</span>
        {fileCount > 0 && (
          <button className="files-toggle" onClick={onToggleFiles}>
            Files ({fileCount})
          </button>
        )}
      </header>
      <div className="messages">
        {messages.length === 0 && !error && (
          <p className="placeholder">
            {activeSessionId ? 'Loading...' : 'Send a message to start a new chat.'}
          </p>
        )}
        {error && <p className="error">{error}</p>}
        {messages.map((m, i) => (
          <div key={i}>
            <div className="bubble user">{m.query}</div>
            {m.pending && <div className="bubble bot muted">Thinking...</div>}
            {m.reply && (
              <div className="bubble bot markdown">
                <Markdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                  {m.reply}
                </Markdown>
              </div>
            )}
            {m.error && <div className="bubble bot error">{m.error}</div>}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      {(fileError || uploading > 0 || pending.length > 0) && (
        <div className="composer-status">
          {fileError && <p className="error">{fileError}</p>}
          {uploading > 0 && <p>Uploading...</p>}
          {pending.length > 0 && <p>Attached: {pending.map((f) => f.name).join(', ')}</p>}
        </div>
      )}
      <form className="composer" onSubmit={submit}>
        <input ref={fileInput} type="file" multiple hidden onChange={onFilesChosen} />
        <button type="button" className="attach" onClick={() => fileInput.current.click()}>
          Attach
        </button>
        <textarea
          rows={1}
          placeholder="Type a message..."
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={onKeyDown}
        />
        <button type="submit" disabled={sending || uploading > 0 || !prompt.trim()}>
          Send
        </button>
      </form>
    </main>
  )
}

