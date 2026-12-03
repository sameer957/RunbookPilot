// All calls to the FastAPI backend live here, so the pages never build URLs themselves.

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type TicketStatus = 'new' | 'triaged' | 'escalated' | 'resolved' | 'rejected' | 'with_l3'

export interface Ticket {
  id: string
  customer: string
  title: string
  description: string
  status: TicketStatus
  predicted_runbook: string | null
  predicted_level: string | null
  suggested_fix: string | null
  confidence: number | null
  created_at: string
}

export interface Runbook {
  id: string
  title: string
  module: string | null
  level: string | null
}

export interface AuditEntry {
  id: number
  ticket_id: string
  action: string
  actor: string
  note: string | null
  created_at: string
}

export interface Stats {
  total_tickets: number
  by_status: Record<string, number>
  by_customer: Record<string, number>
  auto_triaged_pct: number | null
  escalation_pct: number | null
  approval_rate: number | null
  estimated_hours_saved: number
}

// Error with the backend's message (FastAPI puts it in "detail"), so the UI can show it.
export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers },
    })
  } catch {
    throw new ApiError(0, `Cannot reach the backend at ${API_URL}. Is it running?`)
  }
  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      // 422 validation errors come as a list; other errors as a string.
      message = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      // Not JSON: keep the status text.
    }
    throw new ApiError(res.status, message)
  }
  return res.json() as Promise<T>
}

function query(params: Record<string, string | undefined>): string {
  const q = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value) q.set(key, value)
  }
  const s = q.toString()
  return s ? `?${s}` : ''
}

export const api = {
  listTickets: (filters: { customer?: string; status?: string } = {}) =>
    request<Ticket[]>(`/tickets${query(filters)}`),

  getTicket: (id: string) => request<Ticket>(`/tickets/${encodeURIComponent(id)}`),

  // Proposes a fix only. Nothing is executed by the backend.
  triage: (id: string) =>
    request<Ticket>(`/tickets/${encodeURIComponent(id)}/triage`, { method: 'POST' }),

  approve: (id: string, note?: string) =>
    request<Ticket>(`/tickets/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
      body: JSON.stringify({ note: note || null }),
    }),

  // correctRunbookId null means "none of the runbooks, needs L3".
  reject: (id: string, correctRunbookId: string | null, note: string) =>
    request<Ticket>(`/tickets/${encodeURIComponent(id)}/reject`, {
      method: 'POST',
      body: JSON.stringify({ correct_runbook_id: correctRunbookId, note }),
    }),

  escalate: (id: string) =>
    request<Ticket>(`/tickets/${encodeURIComponent(id)}/escalate`, {
      method: 'POST',
      body: JSON.stringify({}),
    }),

  listRunbooks: () => request<Runbook[]>('/runbooks'),

  listAudit: (ticketId?: string, limit = 200) =>
    request<AuditEntry[]>(`/audit${query({ ticket_id: ticketId, limit: String(limit) })}`),

  getStats: () => request<Stats>('/stats'),
}

// The backend stores UTC times without a timezone suffix; add "Z" so the browser
// doesn't read them as local time.
export function formatTime(iso: string): string {
  const hasZone = /[zZ]|[+-]\d\d:\d\d$/.test(iso)
  return new Date(hasZone ? iso : `${iso}Z`).toLocaleString()
}

// Turn anything thrown into a message the UI can show.
export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}
