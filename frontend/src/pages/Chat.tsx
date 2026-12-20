import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link, useParams } from 'react-router-dom'

import { useChatStore, type ChatFailure, type Turn } from '../chat/context'
import { Mark } from '../components/Mark'
import { btnPrimary, btnSecondary } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { ACTION_LABELS } from '../lib/labels'

const SUGGESTIONS = [
  { title: 'What needs my attention?', hint: 'Exceptions, reviews and unpaid invoices' },
  { title: 'How much is still outstanding?', hint: 'Totals by currency' },
  { title: 'Which payments are unmatched?', hint: 'Money with no invoice' },
  { title: 'Suggest matches I should confirm', hint: 'It proposes, you approve' },
]
const NO_TURNS: Turn[] = []

function Thinking() {
  return (
    <div className="flex items-center gap-3" role="status" aria-label="The assistant is thinking">
      <span className="mt-0.5 shrink-0">
        <Mark size={22} />
      </span>
      <div className="flex gap-1 rounded-lg rounded-tl-none border border-rule bg-paper px-4 py-3">
        {[0, 150, 300].map((delay) => (
          <span
            key={delay}
            className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted"
            style={{ animationDelay: `${delay}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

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

  const empty = messages.length === 0 && !pending

  return (
    <div className="flex h-[calc(100vh-15rem)] min-h-[30rem] flex-col overflow-hidden rounded border border-rule bg-sheet shadow-[4px_4px_0_var(--color-rule)]">
      <div className="flex items-center gap-2 border-b border-rule bg-paper px-4 py-2.5">
        <Mark size={20} />
        <span className="font-display text-sm font-extrabold text-ink">FinCore assistant</span>
        <span className="ml-auto flex items-center gap-1.5 text-xs text-muted">
          <span className="h-2 w-2 rounded-full bg-[#1E5B3A]" aria-hidden="true" />
          Read-only until you approve
        </span>
      </div>

      <div
        className="flex-1 space-y-5 overflow-y-auto p-4 sm:p-6"
        role="log"
        aria-live="polite"
        aria-label="Conversation"
      >
        {empty && (
          <div className="mx-auto max-w-2xl space-y-6 py-4 sm:py-8">
            <div className="text-center">
              <div className="mb-3 flex justify-center">
                <Mark size={40} />
              </div>
              <h2 className="font-display text-2xl font-extrabold text-ink">
                Ask your books a question
              </h2>
              <p className="mt-1 text-sm text-muted">
                The assistant reads your invoices, payments and matches. It can suggest actions,
                but nothing happens until you approve it.
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s.title}
                  onClick={() => submit(s.title)}
                  className="rounded border border-rule bg-sheet p-3 text-left transition-shadow hover:border-brand hover:shadow-[3px_3px_0_var(--color-rule)]"
                >
                  <span className="block text-sm font-semibold text-ink">{s.title}</span>
                  <span className="mt-0.5 block text-xs text-muted">{s.hint}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, index) =>
          m.role === 'user' ? (
            <div key={index} className="flex justify-end">
              <div className="max-w-[85%] rounded-lg rounded-tr-none bg-brand px-4 py-2.5 text-sm text-white sm:max-w-[75%]">
                <p className="whitespace-pre-wrap">{m.content}</p>
              </div>
            </div>
          ) : (
            <div key={index} className="flex items-start gap-3">
              <span className="mt-0.5 shrink-0">
                <Mark size={22} />
              </span>
              <div className="max-w-[88%] space-y-2 sm:max-w-[80%]">
                <div className="rounded-lg rounded-tl-none border border-rule bg-paper px-4 py-3 text-sm text-ink">
                  <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
                </div>
                {m.tools && m.tools.length > 0 && (
                  <p className="flex flex-wrap items-center gap-1.5 text-xs text-muted">
                    Looked at
                    {[...new Set(m.tools.map((t) => t.name))].map((name) => (
                      <span
                        key={name}
                        className="rounded-sm border border-rule bg-sheet px-1.5 py-0.5 font-mono text-[11px]"
                      >
                        {name}
                      </span>
                    ))}
                  </p>
                )}
                {m.proposals?.map((p) => (
                  <Link
                    key={p.id}
                    to={`/c/${connectionId}/proposals`}
                    className="block rounded border border-[#7A5A0B]/40 bg-[#F6EBCB] px-3 py-2 text-xs text-[#7A5A0B] hover:border-[#7A5A0B]"
                  >
                    <span className="font-semibold uppercase tracking-wide">
                      Needs your approval
                    </span>
                    <span className="mt-0.5 block text-sm font-medium">
                      {ACTION_LABELS[p.action_type]}
                    </span>
                    <span className="block">{p.reason}</span>
                    <span className="mt-1 block font-semibold underline">Review in Proposals →</span>
                  </Link>
                ))}
              </div>
            </div>
          ),
        )}

        {pending && <Thinking />}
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

      <form onSubmit={onSubmit} className="border-t border-rule bg-paper p-3">
        <div className="flex items-end gap-2">
          <textarea
            className="max-h-40 flex-1 resize-none rounded border border-rule bg-white px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none"
            rows={2}
            maxLength={4000}
            aria-label="Message the assistant"
            placeholder="Ask about your invoices, payments or matches…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
          />
          <button
            className={`${btnPrimary} h-10 px-5`}
            type="submit"
            disabled={pending || !input.trim()}
          >
            Send
          </button>
        </div>
        <p className="mt-1.5 text-[11px] text-muted">
          Enter to send · Shift+Enter for a new line
        </p>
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
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-ink">Assistant</h1>
          <p className="max-w-2xl text-sm text-muted">
            It reads your data and can propose actions, which you approve under Proposals. The
            conversation is kept until you sign out or close the tab.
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