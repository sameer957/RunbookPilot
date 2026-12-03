// A small horizontal bar chart in plain HTML: one series, so one color and no legend.
// Each bar is labeled with its name and value, so the chart reads without hovering.

export interface Bar {
  label: string
  value: number
}

export default function BarChart({ title, bars }: { title: string; bars: Bar[] }) {
  const max = Math.max(1, ...bars.map((b) => b.value))
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="mb-4 text-sm font-semibold text-slate-700">{title}</h2>
      {bars.length === 0 ? (
        <p className="text-sm text-slate-500">No data yet.</p>
      ) : (
        <ul className="space-y-2">
          {bars.map((bar) => (
            <li
              key={bar.label}
              className="grid grid-cols-[8rem_1fr_2.5rem] items-center gap-3 rounded px-1 py-0.5 hover:bg-slate-50"
              title={`${bar.label}: ${bar.value}`}
            >
              <span className="truncate text-sm text-slate-600">{bar.label}</span>
              <div className="h-4">
                <div
                  className="h-full rounded-r bg-[#257de0]"
                  // Keep a sliver visible for zero so the row doesn't look broken.
                  style={{ width: bar.value === 0 ? '2px' : `${(bar.value / max) * 100}%` }}
                />
              </div>
              <span className="text-right text-sm tabular-nums text-slate-800">{bar.value}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
