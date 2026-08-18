import { CheckCircle2, Loader2, XCircle, UploadCloud } from 'lucide-react'

const STATUS_CONFIG = {
  uploaded: { label: 'Uploaded', className: 'bg-slate-100 text-slate-600', icon: UploadCloud },
  processing: { label: 'Processing', className: 'bg-amber-100 text-amber-700', icon: Loader2 },
  completed: { label: 'Completed', className: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
  failed: { label: 'Failed', className: 'bg-red-100 text-red-700', icon: XCircle },
}

export default function StatusBadge({ status }) {
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.uploaded
  const Icon = config.icon
  const spinning = status === 'processing'

  return (
    <span className={`badge ${config.className}`}>
      <Icon size={13} className={spinning ? 'animate-spin' : ''} />
      {config.label}
    </span>
  )
}
