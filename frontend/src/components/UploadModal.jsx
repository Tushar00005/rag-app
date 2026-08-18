import { useState, useRef } from 'react'
import { X, UploadCloud, Loader2 } from 'lucide-react'
import { uploadDocument } from '../services/documentService'
import { extractErrorMessage } from '../services/api'

export default function UploadModal({ onClose, onUploaded }) {
  const [dragOver, setDragOver] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  const handleFile = async (file) => {
    if (!file) return
    setError('')

    const allowed = ['pdf', 'docx', 'txt']
    const ext = file.name.split('.').pop().toLowerCase()
    if (!allowed.includes(ext)) {
      setError(`Unsupported file type ".${ext}". Please upload a PDF, DOCX, or TXT file.`)
      return
    }
    if (file.size > 20 * 1024 * 1024) {
      setError('File exceeds the 20MB size limit.')
      return
    }

    setUploading(true)
    setProgress(0)
    try {
      await uploadDocument(file, (evt) => {
        if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total))
      })
      onUploaded()
      onClose()
    } catch (err) {
      setError(extractErrorMessage(err, 'Upload failed. Please try again.'))
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-lg font-bold text-slate-900">Upload Document</h3>
          <button onClick={onClose} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600">
            <X size={20} />
          </button>
        </div>

        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragOver(false)
            handleFile(e.dataTransfer.files?.[0])
          }}
          onClick={() => inputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
            dragOver ? 'border-brand-500 bg-brand-50' : 'border-slate-300 hover:border-brand-400'
          }`}
        >
          {uploading ? (
            <>
              <Loader2 className="mb-3 animate-spin text-brand-600" size={32} />
              <p className="text-sm font-medium text-slate-700">Uploading & processing... {progress}%</p>
              <p className="mt-1 text-xs text-slate-500">Extracting text, chunking, and generating embeddings</p>
            </>
          ) : (
            <>
              <UploadCloud className="mb-3 text-slate-400" size={32} />
              <p className="text-sm font-medium text-slate-700">Drop a file here or click to browse</p>
              <p className="mt-1 text-xs text-slate-500">PDF, DOCX, or TXT — up to 20MB</p>
            </>
          )}
        </div>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />

        {error && <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{error}</p>}
      </div>
    </div>
  )
}
