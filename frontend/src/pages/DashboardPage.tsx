import { useEffect, useState } from 'react'
import { api, errorMessage, type Stats } from '../api'
import BarChart from '../components/BarChart'
import ErrorBox from '../components/ErrorBox'
import { STATUS_ORDER, statusLabel } from '../status'

// The API sends null when there is nothing to divide by yet (e.g. no decisions made).
function percent(value: number | null): string {
  return value === null ? '—' : `${value}%`
}

function Card({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-2 text-3xl font-semibold tabular-nums">{value}</p>
      <p className="mt-1 text-xs text-slate-400">{hint}</p>
    </div>
  )
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getStats().then(setStats).catch((err) => setError(errorMessage(err)))
  }, [])

  if (error) return <ErrorBox message={error} />
  if (!stats) return <p className="text-slate-500">Loading…</p>

  // Fixed status order, so bars don't jump around as counts change.
  const statusBars = STATUS_ORDER.map((s) => ({ label: statusLabel(s), value: stats.by_status[s] ?? 0 }))
  const customerBars = Object.entries(stats.by_customer)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([label, value]) => ({ label, value }))

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        <Card label="Total tickets" value={String(stats.total_tickets)} hint="All customers" />
        <Card label="Auto-triaged" value={percent(stats.auto_triaged_pct)} hint="AI matched a runbook" />
        <Card label="Escalated" value={percent(stats.escalation_pct)} hint="No match, sent to L3" />
        <Card label="Approval rate" value={percent(stats.approval_rate)} hint="Approved / human decisions" />
        <Card
          label="Hours saved"
          value={String(Number(stats.estimated_hours_saved.toFixed(2)))}
          hint="Resolved tickets × 15 min"
        />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <BarChart title="Tickets by status" bars={statusBars} />
        <BarChart title="Tickets by customer" bars={customerBars} />
      </div>
    </div>
  )
}
