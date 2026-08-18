import { User, Sparkles, FileText } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user'

  return (
    <div className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-600 text-white">
          <Sparkles size={16} />
        </div>
      )}

      <div className={`max-w-2xl ${isUser ? 'order-1' : ''}`}>
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
            isUser ? 'bg-brand-600 text-white' : 'border border-slate-200 bg-white text-slate-800'
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose prose-sm max-w-none prose-p:my-1.5">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-2">
            {message.sources.map((source, idx) => (
              <div
                key={idx}
                className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-600"
                title={`Similarity score: ${source.similarity_score}`}
              >
                <FileText size={12} className="text-brand-600" />
                <span className="font-medium">{source.filename}</span>
                {source.page_number && <span className="text-slate-400">· Page {source.page_number}</span>}
              </div>
            ))}
          </div>
        )}
      </div>

      {isUser && (
        <div className="order-2 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
          <User size={16} />
        </div>
      )}
    </div>
  )
}
