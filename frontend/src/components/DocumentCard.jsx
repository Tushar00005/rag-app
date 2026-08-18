import { FileText, Trash2, Layers } from 'lucide-react'
import { format } from 'date-fns'
import StatusBadge from './StatusBadge'

const FILE_ICON_COLOR = {
  pdf: 'text-red-500 bg-red-50',
  docx: 'text-blue-500 bg-blue-50',
  txt: 'text-slate-500 bg-slate-100',
}

export default function DocumentCard({ document, onDelete }) {
  const iconClass = FILE_ICON_COLOR[document.file_type] || 'text-slate-500 bg-slate-100'

  return (
    <div className="card flex items-center justify-between gap-4 p-4">
      <div className="flex min-w-0 items-center gap-3">
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${iconClass}`}>
          <FileText size={20} />
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-slate-800">{document.filename}</p>
          <div className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
            <span className="uppercase">{document.file_type}</span>
            <span>{(document.file_size / 1024).toFixed(1)} KB</span>
            <span>{format(new Date(document.uploaded_at), 'MMM d, yyyy h:mm a')}</span>
            {document.status === 'completed' && (
              <span className="flex items-center gap-1">
                <Layers size={12} /> {document.chunk_count} chunks
              </span>
            )}
          </div>
          {document.status === 'failed' && document.error_message && (
            <p className="mt-1 text-xs text-red-500">{document.error_message}</p>
          )}
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-3">
        <StatusBadge status={document.status} />
        <button
          onClick={() => onDelete(document.id)}
          className="rounded-lg p-2 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
          title="Delete document"
        >
          <Trash2 size={16} />
        </button>
      </div>
    </div>
  )
}
