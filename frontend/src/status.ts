import type { TicketStatus } from './api'

// Label and badge colors per status. The badge always shows the label too,
// so color is never the only signal.
export const STATUS_STYLES: Record<TicketStatus, { label: string; className: string }> = {
  new: { label: 'New', className: 'bg-slate-100 text-slate-700 ring-slate-300' },
  triaged: { label: 'Triaged', className: 'bg-blue-50 text-blue-700 ring-blue-200' },
  escalated: { label: 'Escalated', className: 'bg-amber-50 text-amber-800 ring-amber-300' },
  resolved: { label: 'Resolved', className: 'bg-green-50 text-green-700 ring-green-200' },
  rejected: { label: 'Rejected', className: 'bg-red-50 text-red-700 ring-red-200' },
  with_l3: { label: 'With L3', className: 'bg-violet-50 text-violet-700 ring-violet-200' },
}

export const STATUS_ORDER: TicketStatus[] = ['new', 'triaged', 'escalated', 'resolved', 'rejected', 'with_l3']

export function statusLabel(status: string): string {
  return STATUS_STYLES[status as TicketStatus]?.label ?? status
}
