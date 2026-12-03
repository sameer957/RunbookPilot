import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage, type Ticket } from '../api'
import ErrorBox from '../components/ErrorBox'
import StatusBadge from '../components/StatusBadge'
import { STATUS_ORDER, statusLabel } from '../status'

export default function TicketsPage() {
  const navigate = useNavigate()
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [customers, setCustomers] = useState<string[]>([])
  const [customer, setCustomer] = useState('')
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Customer names for the filter come from the backend, not a hard-coded list.
  useEffect(() => {
    api.getStats().then((s) => setCustomers(Object.keys(s.by_customer).sort())).catch(() => {})
  }, [])

  // Customer and status are filtered by the API; the search box filters what came back.
  useEffect(() => {
    api
      .listTickets({ customer: customer || undefined, status: status || undefined })
      .then((list) => {
        setTickets(list)
        setError('')
      })
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false))
  }, [customer, status])

  function changeFilter(set: (value: string) => void, value: string) {
    setLoading(true)
    set(value)
  }

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return tickets
    return tickets.filter((t) =>
      [t.id, t.title, t.description, t.predicted_runbook ?? ''].some((field) => field.toLowerCase().includes(q)),
    )
  }, [tickets, search])

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search"
          placeholder="Search tickets…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-64 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
          aria-label="Search tickets"
        />
        <select
          value={customer}
          onChange={(e) => changeFilter(setCustomer, e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
          aria-label="Filter by customer"
        >
          <option value="">All customers</option>
          {customers.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => changeFilter(setStatus, e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
          aria-label="Filter by status"
        >
          <option value="">All statuses</option>
          {STATUS_ORDER.map((s) => (
            <option key={s} value={s}>
              {statusLabel(s)}
            </option>
          ))}
        </select>
        <span className="ml-auto text-sm text-slate-500">
          {loading ? 'Loading…' : `${visible.length} of ${tickets.length} tickets`}
        </span>
      </div>

      {error && <ErrorBox message={error} />}

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-3">Ticket</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">AI runbook</th>
              <th className="px-4 py-3 text-right">Confidence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {visible.map((t) => (
              <tr
                key={t.id}
                onClick={() => navigate(`/tickets/${t.id}`)}
                className="cursor-pointer hover:bg-blue-50/50"
              >
                <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-600">{t.id}</td>
                <td className="whitespace-nowrap px-4 py-3 text-slate-600">{t.customer}</td>
                <td className="px-4 py-3">{t.title}</td>
                <td className="px-4 py-3">
                  <StatusBadge status={t.status} />
                </td>
                <td className="whitespace-nowrap px-4 py-3 font-mono text-xs">
                  {t.predicted_runbook ?? <span className="text-slate-400">—</span>}
                </td>
                <td className="px-4 py-3 text-right tabular-nums">
                  {/* Confidence only means something for a runbook match; escalations show a dash. */}
                  {t.confidence === null || !t.predicted_runbook ? (
                    <span className="text-slate-400">—</span>
                  ) : (
                    `${Math.round(t.confidence * 100)}%`
                  )}
                </td>
              </tr>
            ))}
            {!loading && visible.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  No tickets match.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
