import { useDispatch, useSelector } from 'react-redux'
import { removeFile } from '../store/chatSlice'

const NOTES = {
  unsent: 'Sends with your next message',
  full: 'In context',
  partial: 'Partly in context (too long)',
  out: 'Not in context',
}

export default function FilesPanel({ onClose }) {
  const dispatch = useDispatch()
  const userId = useSelector((s) => s.user.user.userId)
  const { files, pending, sending } = useSelector((s) => s.chat)

  function remove(file) {
    if (!confirm(`Permanently delete "${file.name}"?`)) return
    dispatch(removeFile({ userId, attachmentId: file.attachmentId }))
  }

  return (
    <aside className="files-panel">
      <div className="files-header">
        <span>Files</span>
        <button aria-label="Close file list" onClick={onClose}>
          &times;
        </button>
      </div>
      <ul>
        {[...files, ...pending].map((f) => (
          <li key={f.attachmentId} className={f.context === 'out' ? 'out' : ''}>
            <div>
              <span className="file-name" title={f.name}>
                {f.name}
              </span>
              <span className="file-note">{NOTES[f.context]}</span>
            </div>
            <button
              className="file-delete"
              title="Delete this file"
              aria-label={`Delete ${f.name}`}
              disabled={sending}
              onClick={() => remove(f)}
            >
              &times;
            </button>
          </li>
        ))}
      </ul>
      {files.some((f) => f.context !== 'out') && (
        <p className="files-hint">Web search is off while files are in context.</p>
      )}
    </aside>
  )
}
