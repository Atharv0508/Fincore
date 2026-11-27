import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link, useParams } from 'react-router-dom'

import { btnPrimary, inputCls } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { ACTION_LABELS } from '../lib/labels'
import { useChat } from '../lib/queries'
import type { ChatMessage, Proposal, ToolCallInfo } from '../lib/types'

type Turn = ChatMessage & { tools?: ToolCallInfo[]; proposals?: Proposal[] }

const SUGGESTIONS = [
  'What needs my attention?',
  'How much is still outstanding?',
  'Which payments are unmatched?',
]

function ChatPanel({ connectionId }: { connectionId: string }) {
  const chat = useChat(connectionId)
  const [messages, setMessages] = useState<Turn[]>([])
  const [input, setInput] = useState('')
  const [error, setError] = useState<Error | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, chat.isPending])

  async function send(raw: string) {
    const text = raw.trim()
    if (!text || chat.isPending) return
    const history = messages
    const next: Turn[] = [...history, { role: 'user', content: text }]
    setMessages(next)
    setInput('')
    setError(null)
    try {
      const res = await chat.mutateAsync(
        next.slice(-20).map(({ role, content }) => ({ role, content })),
      )
      setMessages([
        ...next,
        { role: 'assistant', content: res.reply, tools: res.tool_calls, proposals: res.proposals },
      ])
    } catch (e) {
      setMessages(history)
      setInput(text)
      setError(e instanceof Error ? e : new Error('Request failed'))
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    void send(input)
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      void send(input)
    }
  }

  return (
    <div className="flex h-[72vh] flex-col rounded-xl border border-slate-200 bg-white">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="space-y-3 text-center text-sm text-slate-500">
            <p>Ask about your invoices, payments and reconciliation status.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => void send(s)}
                  className="rounded-full border border-slate-300 px-3 py-1 text-slate-700 hover:bg-slate-50"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, index) => (
          <div key={index} className={m.role === 'user' ? 'flex justify-end' : 'flex'}>
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-2 text-sm ${
                m.role === 'user' ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-900'
              }`}
            >
              <p className="whitespace-pre-wrap">{m.content}</p>
              {m.tools && m.tools.length > 0 && (
                <p className="mt-2 text-xs text-slate-500">
                  Looked at: {[...new Set(m.tools.map((t) => t.name))].join(', ')}
                </p>
              )}
              {m.proposals?.map((p) => (
                <Link
                  key={p.id}
                  to={`/c/${connectionId}/proposals`}
                  className="mt-2 block rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-800"
                >
                  Waiting for your approval: {ACTION_LABELS[p.action_type]} — {p.reason}
                </Link>
              ))}
            </div>
          </div>
        ))}

        {chat.isPending && <p className="text-sm text-slate-500">Thinking…</p>}
        <div ref={bottomRef} />
      </div>

      {error && (
        <div className="px-4 pb-2">
          <ErrorBox error={error} />
        </div>
      )}

      <form onSubmit={onSubmit} className="flex gap-2 border-t border-slate-200 p-3">
        <textarea
          className={`${inputCls} flex-1 resize-none`}
          rows={2}
          maxLength={4000}
          placeholder="Ask a question… (Enter to send, Shift+Enter for a new line)"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
        />
        <button className={btnPrimary} type="submit" disabled={chat.isPending || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  )
}

export default function ChatPage() {
  const { connectionId = '' } = useParams()
  // key: switching connections starts a fresh conversation
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Assistant</h1>
        <p className="text-sm text-slate-500">
          It reads your data and can propose actions, which you approve under Proposals.
        </p>
      </div>
      <ChatPanel key={connectionId} connectionId={connectionId} />
    </div>
  )
}