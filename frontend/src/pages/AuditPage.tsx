import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorMessage, formatTime, type AuditEntry } from '../api'
import ErrorBox from '../components/ErrorBox'

export default function AuditPage() {
  const [entries, setEntries] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .listAudit()
      .then(setEntries)
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-500">
        Every decision by the AI and by people, newest first{entries.length >= 200 ? ' (latest 200)' : ''}.
      </p>
      {error && <ErrorBox message={error} />}
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-3">Time</th>
              <th className="px-4 py-3">Ticket</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Note</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {entries.map((a) => (
              <tr key={a.id}>
                <td className="whitespace-nowrap px-4 py-3 text-slate-600">{formatTime(a.created_at)}</td>
                <td className="whitespace-nowrap px-4 py-3 font-mono text-xs">
                  <Link to={`/tickets/${a.ticket_id}`} className="text-blue-700 hover:underline">
                    {a.ticket_id}
                  </Link>
                </td>
                <td className="px-4 py-3 font-medium">{a.action}</td>
                <td className="whitespace-nowrap px-4 py-3 text-slate-600">{a.actor}</td>
                <td className="px-4 py-3 text-slate-700">{a.note ?? ''}</td>
              </tr>
            ))}
            {!loading && entries.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                  No actions recorded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
