import type { TicketStatus } from '../api'
import { STATUS_STYLES } from '../status'

export default function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status as TicketStatus] ?? {
    label: status,
    className: 'bg-slate-100 text-slate-700 ring-slate-300',
  }
  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${style.className}`}>
      {style.label}
    </span>
  )
}
