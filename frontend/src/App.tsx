import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import AuditPage from './pages/AuditPage'
import DashboardPage from './pages/DashboardPage'
import TicketDetailPage from './pages/TicketDetailPage'
import TicketsPage from './pages/TicketsPage'

const NAV = [
  { to: '/tickets', label: 'Tickets' },
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/audit', label: 'Audit log' },
]

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-4 px-6 pt-5">
          <div className="pb-4">
            <h1 className="text-xl font-bold tracking-tight">RunbookPilot</h1>
            <p className="text-sm text-slate-500">Human-in-the-loop AI triage for SAP support</p>
          </div>
          <nav className="flex gap-1">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `border-b-2 px-3 pb-3 text-sm font-medium ${
                    isActive ? 'border-blue-600 text-blue-700' : 'border-transparent text-slate-600 hover:text-slate-900'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
        {/* The core promise of the demo, visible on every page. */}
        <div className="border-t border-amber-200 bg-amber-50">
          <p className="mx-auto max-w-6xl px-6 py-2 text-sm text-amber-900">
            <strong>No fix is ever executed automatically.</strong> The AI only proposes; a person approves, rejects or
            escalates, and the support engineer carries out the fix in SAP.
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">
        <Routes>
          <Route path="/" element={<Navigate to="/tickets" replace />} />
          <Route path="/tickets" element={<TicketsPage />} />
          <Route path="/tickets/:id" element={<TicketDetailPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="*" element={<p className="text-slate-600">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  )
}
