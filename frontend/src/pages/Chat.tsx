import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link, useParams } from 'react-router-dom'

import { useChatStore, type ChatFailure, type Turn } from '../chat/context'
import { btnPrimary, btnSecondary, inputCls } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { ACTION_LABELS } from '../lib/labels'

const SUGGESTIONS = [
  'What needs my attention?',
  'How much is still outstanding?',
  'Which payments are unmatched?',
]
const NO_TURNS: Turn[] = []

function ChatPanel({ connectionId }: { connectionId: string }) {
  const store = useChatStore()
  const messages = store.conversations[connectionId] ?? NO_TURNS
  const pending = store.pending[connectionId] === true
  const failure: ChatFailure | undefined = store.failures[connectionId]
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, pending])

  function submit(text: string) {
    if (!text.trim() || pending) return
    setInput('')
    void store.send(connectionId, text)
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    submit(input)
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit(input)
    }
  }

  return (
    <div className="flex h-[72vh] flex-col rounded-xl border border-slate-200 bg-white">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 && !pending && (
          <div className="space-y-3 text-center text-sm text-slate-500">
            <p>Ask about your invoices, payments and reconciliation status.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => submit(s)}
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

        {pending && <p className="text-sm text-slate-500">Thinking…</p>}
        <div ref={bottomRef} />
      </div>

      {failure && (
        <div className="px-4 pb-2">
          <ErrorBox
            error={new Error(failure.message)}
            onRetry={() => void store.send(connectionId, failure.text)}
          />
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
        <button className={btnPrimary} type="submit" disabled={pending || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  )
}

export default function ChatPage() {
  const { connectionId = '' } = useParams()
  const store = useChatStore()
  const hasMessages = (store.conversations[connectionId]?.length ?? 0) > 0
  const pending = store.pending[connectionId] === true

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Assistant</h1>
          <p className="text-sm text-slate-500">
            It reads your data and can propose actions, which you approve under Proposals.
            The conversation is kept until you sign out or close the tab.
          </p>
        </div>
        <button
          className={btnSecondary}
          disabled={pending || !hasMessages}
          onClick={() => store.clear(connectionId)}
        >
          Clear conversation
        </button>
      </div>
      {/* key: the typed-but-unsent text resets when you switch connections */}
      <ChatPanel key={connectionId} connectionId={connectionId} />
    </div>
  )
}