import { useEffect, useState, useCallback } from 'react'
import { FileText, Loader2, Plus, Search } from 'lucide-react'
import AppLayout from '../components/AppLayout'
import DocumentCard from '../components/DocumentCard'
import UploadModal from '../components/UploadModal'
import { listDocuments, deleteDocument } from '../services/documentService'
import { extractErrorMessage } from '../services/api'

const POLL_INTERVAL_MS = 4000

export default function Documents() {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showUpload, setShowUpload] = useState(false)
  const [search, setSearch] = useState('')

  const loadDocuments = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const data = await listDocuments()
      setDocuments(data)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load documents.'))
    } finally {
      if (!silent) setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDocuments()
  }, [loadDocuments])

  // Poll while any document is still processing, so status updates without a manual refresh.
  useEffect(() => {
    const hasProcessing = documents.some((d) => d.status === 'processing' || d.status === 'uploaded')
    if (!hasProcessing) return
    const interval = setInterval(() => loadDocuments(true), POLL_INTERVAL_MS)
    return () => clearInterval(interval)
  }, [documents, loadDocuments])

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this document and all its chunks? This cannot be undone.')) return
    try {
      await deleteDocument(id)
      setDocuments((prev) => prev.filter((d) => d.id !== id))
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not delete document.'))
    }
  }

  const filtered = documents.filter((d) => d.filename.toLowerCase().includes(search.toLowerCase()))

  return (
    <AppLayout>
      <div className="mx-auto max-w-5xl px-6 py-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Documents</h1>
            <p className="mt-1 text-sm text-slate-500">Manage your uploaded knowledge base files</p>
          </div>
          <button onClick={() => setShowUpload(true)} className="btn-primary">
            <Plus size={16} /> Upload Document
          </button>
        </div>

        <div className="relative mb-5">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={16} />
          <input
            className="input-field pl-9"
            placeholder="Search documents by filename..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {error && <p className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{error}</p>}

        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="animate-spin text-brand-600" size={28} />
          </div>
        ) : filtered.length === 0 ? (
          <div className="card flex flex-col items-center justify-center py-16 text-center">
            <FileText className="mb-3 text-slate-300" size={36} />
            <p className="text-sm font-medium text-slate-600">
              {documents.length === 0 ? 'No documents yet' : 'No documents match your search'}
            </p>
            {documents.length === 0 && (
              <button onClick={() => setShowUpload(true)} className="btn-primary mt-4">
                <Plus size={16} /> Upload your first document
              </button>
            )}
          </div>
        ) : (
          <div className="space-y-3">
            {filtered.map((doc) => (
              <DocumentCard key={doc.id} document={doc} onDelete={handleDelete} />
            ))}
          </div>
        )}
      </div>

      {showUpload && <UploadModal onClose={() => setShowUpload(false)} onUploaded={() => loadDocuments()} />}
    </AppLayout>
  )
}
