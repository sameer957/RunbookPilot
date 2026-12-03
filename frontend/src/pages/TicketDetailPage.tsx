import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, errorMessage, formatTime, type AuditEntry, type Runbook, type Ticket } from '../api'
import ErrorBox from '../components/ErrorBox'
import StatusBadge from '../components/StatusBadge'

// Value for the "None, needs L3" choice in the reject dropdown (sent to the API as null).
const NEEDS_L3 = '__none__'

export default function TicketDetailPage() {
  const { id = '' } = useParams()
  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<'' | 'triage' | 'action'>('')
  const [showReject, setShowReject] = useState(false)

  // Bumped after each action to reload the ticket and its history.
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    Promise.all([api.getTicket(id), api.listAudit(id)])
      .then(([t, a]) => {
        setTicket(t)
        setAudit(a)
      })
      .catch((err) => setError(errorMessage(err)))
  }, [id, reloadKey])

  // Runs one backend action, then reloads the ticket and its audit history.
  async function run(kind: 'triage' | 'action', action: () => Promise<unknown>) {
    setBusy(kind)
    setError('')
    try {
      await action()
      setShowReject(false)
      setReloadKey((k) => k + 1)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy('')
    }
  }

  if (!ticket) {
    return error ? <ErrorBox message={error} /> : <p className="text-slate-500">Loading…</p>
  }

  const hasSuggestion = ticket.status !== 'new'

  return (
    <div className="space-y-6">
      <Link to="/tickets" className="text-sm text-blue-700 hover:underline">
        ← All tickets
      </Link>

      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="font-mono text-xs text-slate-500">
              {ticket.id} · {ticket.customer}
            </p>
            <h2 className="mt-1 text-lg font-semibold">{ticket.title}</h2>
          </div>
          <StatusBadge status={ticket.status} />
        </div>
        <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{ticket.description}</p>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <h3 className="text-sm font-semibold text-slate-700">AI suggestion</h3>
        {hasSuggestion ? (
          <>
            <dl className="mt-4 grid grid-cols-3 gap-4 text-sm">
              <div>
                <dt className="text-slate-500">Runbook</dt>
                <dd className="mt-1 font-mono">{ticket.predicted_runbook ?? 'None (needs L3)'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Level</dt>
                <dd className="mt-1">{ticket.predicted_level ?? '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Confidence</dt>
                <dd className="mt-1 tabular-nums">
                  {ticket.confidence === null ? '—' : `${Math.round(ticket.confidence * 100)}%`}
                </dd>
              </div>
            </dl>
            <div className="mt-4">
              <p className="text-sm text-slate-500">Suggested fix</p>
              <p className="mt-1 rounded-md bg-slate-50 p-3 text-sm leading-relaxed text-slate-800">
                {ticket.suggested_fix || '—'}
              </p>
            </div>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-500">Not triaged yet.</p>
        )}

        {error && (
          <div className="mt-4">
            <ErrorBox message={error} />
          </div>
        )}

        <div className="mt-6">
          {busy === 'triage' ? (
            <div className="flex items-center gap-3 text-sm text-slate-600" role="status">
              <span className="h-5 w-5 animate-spin rounded-full border-2 border-blue-200 border-t-blue-600" />
              The AI is reading the ticket, this takes up to 40 seconds
            </div>
          ) : (
            <Actions
              ticket={ticket}
              disabled={busy !== ''}
              onTriage={() => run('triage', () => api.triage(ticket.id))}
              onApprove={() => run('action', () => api.approve(ticket.id))}
              onShowReject={() => setShowReject(true)}
              onEscalate={() => run('action', () => api.escalate(ticket.id))}
            />
          )}
        </div>

        {showReject && ticket.status === 'triaged' && (
          <RejectForm
            disabled={busy !== ''}
            onCancel={() => setShowReject(false)}
            onSubmit={(runbookId, note) => run('action', () => api.reject(ticket.id, runbookId, note))}
          />
        )}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <h3 className="text-sm font-semibold text-slate-700">History</h3>
        {audit.length === 0 ? (
          <p className="mt-2 text-sm text-slate-500">No actions yet.</p>
        ) : (
          <ol className="mt-4 space-y-3">
            {audit.map((a) => (
              <li key={a.id} className="border-l-2 border-slate-200 pl-4 text-sm">
                <p>
                  <span className="font-medium">{a.action}</span> <span className="text-slate-500">by {a.actor}</span>
                </p>
                {a.note && <p className="text-slate-700">{a.note}</p>}
                <p className="text-xs text-slate-400">{formatTime(a.created_at)}</p>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  )
}

interface ActionsProps {
  ticket: Ticket
  disabled: boolean
  onTriage: () => void
  onApprove: () => void
  onShowReject: () => void
  onEscalate: () => void
}

// Only the buttons that fit the current status; the backend enforces the same rules (409).
function Actions({ ticket, disabled, onTriage, onApprove, onShowReject, onEscalate }: ActionsProps) {
  const primary = 'rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50'
  const secondary =
    'rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50'

  switch (ticket.status) {
    case 'new':
      return (
        <button className={primary} disabled={disabled} onClick={onTriage}>
          Triage
        </button>
      )
    case 'triaged':
      return (
        <div className="flex flex-wrap items-center gap-3">
          <button className={primary} disabled={disabled} onClick={onApprove}>
            Approve
          </button>
          <button className={secondary} disabled={disabled} onClick={onShowReject}>
            Reject
          </button>
          <span className="text-xs text-slate-500">
            Approving records your decision. You still carry out the fix in SAP yourself.
          </span>
        </div>
      )
    case 'escalated':
      return (
        <button className={primary} disabled={disabled} onClick={onEscalate}>
          Take over (L3)
        </button>
      )
    default:
      return <p className="text-sm text-slate-500">A person has already decided on this ticket. No actions left.</p>
  }
}

interface RejectFormProps {
  disabled: boolean
  onCancel: () => void
  onSubmit: (runbookId: string | null, note: string) => void
}

function RejectForm({ disabled, onCancel, onSubmit }: RejectFormProps) {
  const [runbooks, setRunbooks] = useState<Runbook[]>([])
  const [choice, setChoice] = useState('')
  const [note, setNote] = useState('')
  const [loadError, setLoadError] = useState('')

  useEffect(() => {
    api.listRunbooks().then(setRunbooks).catch((err) => setLoadError(errorMessage(err)))
  }, [])

  function submit(e: FormEvent) {
    e.preventDefault()
    onSubmit(choice === NEEDS_L3 ? null : choice, note.trim())
  }

  return (
    <form onSubmit={submit} className="mt-5 space-y-4 rounded-md border border-slate-200 bg-slate-50 p-4">
      <p className="text-sm font-medium text-slate-700">Reject the AI's suggestion</p>
      {loadError && <ErrorBox message={loadError} />}
      <label className="block text-sm">
        <span className="text-slate-600">Which runbook was right?</span>
        <select
          required
          value={choice}
          onChange={(e) => setChoice(e.target.value)}
          className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2"
        >
          <option value="" disabled>
            Choose…
          </option>
          {runbooks.map((rb) => (
            <option key={rb.id} value={rb.id}>
              {rb.id} {rb.title} ({rb.module}, {rb.level})
            </option>
          ))}
          <option value={NEEDS_L3}>None, needs L3</option>
        </select>
      </label>
      <label className="block text-sm">
        <span className="text-slate-600">Note</span>
        <textarea
          required
          value={note}
          onChange={(e) => setNote(e.target.value)}
          rows={3}
          placeholder="Why was the suggestion wrong?"
          className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2"
        />
      </label>
      <div className="flex gap-3">
        <button
          type="submit"
          disabled={disabled || !choice || !note.trim()}
          className="rounded-md bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
        >
          Reject
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
