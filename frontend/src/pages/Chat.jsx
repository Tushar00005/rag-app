import { useEffect, useState, useRef, useCallback } from 'react'
import { Plus, Send, Trash2, MessageSquare, Loader2, Sparkles } from 'lucide-react'
import AppLayout from '../components/AppLayout'
import ChatMessage from '../components/ChatMessage'
import {
  listConversations,
  createConversation,
  getConversation,
  sendMessage,
  deleteConversation,
} from '../services/chatService'
import { extractErrorMessage } from '../services/api'

export default function Chat() {
  const [conversations, setConversations] = useState([])
  const [activeId, setActiveId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [loadingConvo, setLoadingConvo] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  const loadConversations = useCallback(async () => {
    try {
      const data = await listConversations()
      setConversations(data)
      return data
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load conversations.'))
      return []
    }
  }, [])

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const openConversation = async (id) => {
    setActiveId(id)
    setLoadingConvo(true)
    setError('')
    try {
      const data = await getConversation(id)
      setMessages(data.messages)
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not load this conversation.'))
    } finally {
      setLoadingConvo(false)
    }
  }

  const handleNewConversation = async () => {
    try {
      const convo = await createConversation('New Conversation')
      setConversations((prev) => [convo, ...prev])
      setActiveId(convo.id)
      setMessages([])
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not start a new conversation.'))
    }
  }

  const handleDeleteConversation = async (id, e) => {
    e.stopPropagation()
    if (!window.confirm('Delete this conversation?')) return
    try {
      await deleteConversation(id)
      setConversations((prev) => prev.filter((c) => c.id !== id))
      if (activeId === id) {
        setActiveId(null)
        setMessages([])
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not delete conversation.'))
    }
  }

  const handleSend = async (e) => {
    e.preventDefault()
    if (!input.trim() || sending) return

    let conversationId = activeId
    setError('')

    // Lazily create a conversation on first message if none is active.
    if (!conversationId) {
      try {
        const convo = await createConversation('New Conversation')
        setConversations((prev) => [convo, ...prev])
        conversationId = convo.id
        setActiveId(convo.id)
      } catch (err) {
        setError(extractErrorMessage(err, 'Could not start a new conversation.'))
        return
      }
    }

    const question = input.trim()
    setInput('')
    setMessages((prev) => [...prev, { id: `temp-${Date.now()}`, role: 'user', content: question, sources: [] }])
    setSending(true)

    try {
      const assistantMessage = await sendMessage(conversationId, question)
      setMessages((prev) => [...prev, assistantMessage])
      loadConversations()
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not get a response. Please try again.'))
    } finally {
      setSending(false)
    }
  }

  return (
    <AppLayout>
      <div className="flex h-full">
        <aside className="flex w-72 shrink-0 flex-col border-r border-slate-200 bg-white">
          <div className="p-4">
            <button onClick={handleNewConversation} className="btn-primary w-full">
              <Plus size={16} /> New Conversation
            </button>
          </div>
          <div className="flex-1 space-y-1 overflow-y-auto px-2 pb-4">
            {conversations.map((c) => (
              <div
                key={c.id}
                onClick={() => openConversation(c.id)}
                className={`group flex cursor-pointer items-center justify-between rounded-lg px-3 py-2.5 text-sm transition ${
                  activeId === c.id ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <span className="flex min-w-0 items-center gap-2">
                  <MessageSquare size={14} className="shrink-0" />
                  <span className="truncate">{c.title}</span>
                </span>
                <button
                  onClick={(e) => handleDeleteConversation(c.id, e)}
                  className="shrink-0 rounded p-1 text-slate-400 opacity-0 transition hover:bg-red-100 hover:text-red-600 group-hover:opacity-100"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
            {conversations.length === 0 && (
              <p className="px-3 py-4 text-center text-xs text-slate-400">No conversations yet</p>
            )}
          </div>
        </aside>

        <div className="flex flex-1 flex-col">
          {loadingConvo ? (
            <div className="flex flex-1 items-center justify-center">
              <Loader2 className="animate-spin text-brand-600" size={28} />
            </div>
          ) : !activeId && messages.length === 0 ? (
            <div className="flex flex-1 flex-col items-center justify-center px-6 text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-600 text-white">
                <Sparkles size={28} />
              </div>
              <h2 className="text-xl font-bold text-slate-900">Ask your knowledge base</h2>
              <p className="mt-2 max-w-sm text-sm text-slate-500">
                Ask a natural-language question about your uploaded documents and get a grounded, cited answer.
              </p>
            </div>
          ) : (
            <div className="flex-1 space-y-5 overflow-y-auto px-6 py-6">
              {messages.map((m) => (
                <ChatMessage key={m.id} message={m} />
              ))}
              {sending && (
                <div className="flex items-center gap-2 text-sm text-slate-400">
                  <Loader2 size={14} className="animate-spin" /> Searching your documents and generating an answer...
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          )}

          {error && <p className="mx-6 mb-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{error}</p>}

          <form onSubmit={handleSend} className="border-t border-slate-200 bg-white p-4">
            <div className="mx-auto flex max-w-3xl items-center gap-3">
              <input
                className="input-field flex-1"
                placeholder="Ask a question about your documents..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending}
              />
              <button type="submit" disabled={sending || !input.trim()} className="btn-primary shrink-0">
                <Send size={16} />
              </button>
            </div>
          </form>
        </div>
      </div>
    </AppLayout>
  )
}
