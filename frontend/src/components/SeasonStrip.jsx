import { MONTHS } from '../lib/format'

/** 12-month bar: green = best months, amber = usually avoid, grey = possible. */
export default function SeasonStrip({ best = [], poor = [], highlight }) {
  return (
    <div>
      <div className="grid grid-cols-12 gap-1">
        {MONTHS.map((m) => {
          const cls = best.includes(m) ? 'bg-forest-600 text-white' : poor.includes(m) ? 'bg-amber-200 text-amber-900' : 'bg-sand-100 text-muted'
          return (
            <div key={m} className={`rounded-lg py-2 text-center text-[10px] font-semibold sm:text-xs ${cls} ${highlight === m ? 'ring-2 ring-ink ring-offset-1' : ''}`}>
              {m[0]}<span className="hidden sm:inline">{m.slice(1)}</span>
            </div>
          )
        })}
      </div>
      <div className="mt-2 flex gap-4 text-[11px] text-muted">
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded bg-forest-600" /> Best</span>
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded bg-sand-200" /> Possible</span>
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded bg-amber-200" /> Usually avoid</span>
      </div>
    </div>
  )
}
