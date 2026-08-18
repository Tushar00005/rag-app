import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, CheckCircle2, Loader2, XCircle, Layers, Plus, MessageSquare } from 'lucide-react'
import AppLayout from '../components/AppLayout'
import StatCard from '../components/StatCard'
import UploadModal from '../components/UploadModal'
import StatusBadge from '../components/StatusBadge'
import { getDashboardStats } from '../services/documentService'
import { extractErrorMessage } from '../services/api'
import { format } from 'date-fns'

export default function Dashboard() {
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showUpload, setShowUpload] = useState(false)

  const loadStats = async () => {
    try {
      const data = await getDashboardStats()
      setStats(data)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load dashboard stats.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadStats()
  }, [])

  return (
    <AppLayout>
      <div className="mx-auto max-w-6xl px-6 py-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
            <p className="mt-1 text-sm text-slate-500">Overview of your personal knowledge base</p>
          </div>
          <div className="flex gap-3">
            <button onClick={() => navigate('/chat')} className="btn-secondary">
              <MessageSquare size={16} /> Open Chat
            </button>
            <button onClick={() => setShowUpload(true)} className="btn-primary">
              <Plus size={16} /> Upload Document
            </button>
          </div>
        </div>

        {error && <p className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{error}</p>}

        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="animate-spin text-brand-600" size={28} />
          </div>
        ) : stats ? (
          <>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-5">
              <StatCard label="Total Documents" value={stats.total_documents} icon={FileText} accent="bg-brand-50 text-brand-600" />
              <StatCard label="Processed" value={stats.processed_documents} icon={CheckCircle2} accent="bg-emerald-50 text-emerald-600" />
              <StatCard label="Processing" value={stats.processing_documents} icon={Loader2} accent="bg-amber-50 text-amber-600" />
              <StatCard label="Failed" value={stats.failed_documents} icon={XCircle} accent="bg-red-50 text-red-600" />
              <StatCard label="Total Chunks" value={stats.total_chunks} icon={Layers} accent="bg-violet-50 text-violet-600" />
            </div>

            <div className="mt-8">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-slate-900">Recent Uploads</h2>
                <button onClick={() => navigate('/documents')} className="text-sm font-medium text-brand-600 hover:text-brand-700">
                  View all
                </button>
              </div>

              {stats.recent_uploads.length === 0 ? (
                <div className="card flex flex-col items-center justify-center py-14 text-center">
                  <FileText className="mb-3 text-slate-300" size={36} />
                  <p className="text-sm font-medium text-slate-600">No documents yet</p>
                  <p className="mt-1 text-xs text-slate-400">Upload your first document to get started</p>
                </div>
              ) : (
                <div className="card divide-y divide-slate-100">
                  {stats.recent_uploads.map((doc) => (
                    <div key={doc.id} className="flex items-center justify-between px-4 py-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-800">{doc.filename}</p>
                        <p className="text-xs text-slate-500">{format(new Date(doc.uploaded_at), 'MMM d, yyyy h:mm a')}</p>
                      </div>
                      <StatusBadge status={doc.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        ) : null}
      </div>

      {showUpload && <UploadModal onClose={() => setShowUpload(false)} onUploaded={loadStats} />}
    </AppLayout>
  )
}
