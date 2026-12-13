import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ChipGroup, DestinationSelect, ErrorBox, Field, PageHeader, Segmented, Stepper } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useStored } from '../lib/hooks'
import { num, pkr } from '../lib/format'
import { DEFAULT_PROFILE } from './Plan'

export default function Budget() {
  const { all, meta } = useAppData()
  const [params] = useSearchParams()
  const [profile] = useStored('musafir-profile', DEFAULT_PROFILE)
  const [f, setF] = useState({
    destination_id: params.get('d') || all[0]?.id, travellers: profile.travellers, days: profile.days,
    tier: profile.tier, activities: [], buffer_pct: 0.1,
  })
  const [res, setRes] = useState(null)
  const [error, setError] = useState(null)
  const up = (k) => (v) => setF((s) => ({ ...s, [k]: v }))
  const dest = all.find((d) => d.id === f.destination_id)

  // live recalculation (debounced) whenever the form changes
  useEffect(() => {
    if (!f.destination_id) return
    const t = setTimeout(() => {
      api.budget(f).then((r) => { setRes(r); setError(null) }).catch(setError)
    }, 200)
    return () => clearTimeout(t)
  }, [f])

  const max = res ? Math.max(...res.lines.map((l) => l.high), 1) : 1

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Budget estimator" subtitle="An approximate range for stay, food, local transport and activities." />
      <div className="grid gap-8 lg:grid-cols-[380px_1fr]">
        <div className="card space-y-4 p-5 lg:sticky lg:top-24 lg:self-start">
          <Field label="Destination"><DestinationSelect value={f.destination_id} onChange={(v) => setF((s) => ({ ...s, destination_id: v, activities: [] }))} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Travellers"><Stepper value={f.travellers} onChange={up('travellers')} max={30} /></Field>
            <Field label="Days"><Stepper value={f.days} onChange={up('days')} max={30} /></Field>
          </div>
          <Field label="Comfort"><Segmented options={meta.comfort_tiers} value={f.tier} onChange={up('tier')} /></Field>
          <Field label="Paid activities"><ChipGroup options={dest?.activities || []} value={f.activities} onChange={up('activities')} /></Field>
          <Field label={`Contingency buffer: ${Math.round(f.buffer_pct * 100)}%`}>
            <input type="range" min={0} max={0.3} step={0.05} value={f.buffer_pct} onChange={(e) => up('buffer_pct')(+e.target.value)} className="w-full accent-forest-700" />
          </Field>
        </div>

        <div className="space-y-5">
          <ErrorBox error={error} />
          {res && (
            <>
              <div className="card overflow-hidden">
                <div className="bg-forest-800 p-6 text-white">
                  <p className="text-xs font-semibold uppercase tracking-wider text-white/70">{res.destination} · {res.travellers} people · {res.days} days · {res.tier}</p>
                  <p className="mt-2 text-4xl font-extrabold">{pkr(res.total.mid)}</p>
                  <p className="text-sm text-white/80">likely range {pkr(res.total.low)} – {pkr(res.total.high)} for the group</p>
                </div>
                <div className="grid grid-cols-2 divide-x divide-sand-200">
                  <div className="p-4"><p className="label">Per person</p><p className="text-xl font-bold">{pkr(res.per_person_mid)}</p></div>
                  <div className="p-4"><p className="label">Per day (group)</p><p className="text-xl font-bold">{pkr(res.per_day_mid)}</p></div>
                </div>
              </div>

              <div className="card p-5">
                <h3 className="font-bold">Where the money goes</h3>
                <div className="mt-4 space-y-3">
                  {res.lines.map((l) => (
                    <div key={l.category}>
                      <div className="flex justify-between text-sm"><span className="font-medium">{l.category}</span><span className="font-semibold">{num(l.mid)}</span></div>
                      <div className="relative mt-1 h-2.5 rounded-full bg-sand-100">
                        <div className="absolute h-2.5 rounded-full bg-forest-200" style={{ left: `${(l.low / max) * 100}%`, width: `${((l.high - l.low) / max) * 100}%` }} />
                        <div className="absolute h-2.5 rounded-full bg-forest-600" style={{ width: `${(l.mid / max) * 100}%`, opacity: 0.85 }} />
                      </div>
                      <p className="mt-0.5 text-[11px] text-muted">{l.detail}</p>
                    </div>
                  ))}
                </div>
                {res.skipped_activities?.length > 0 && <p className="mt-3 text-xs text-muted">Not priced: {res.skipped_activities.join(', ')}</p>}
              </div>

              <div className="card overflow-x-auto p-5">
                <h3 className="font-bold">Compare comfort levels (per person)</h3>
                <table className="mt-3 w-full text-sm">
                  <thead><tr className="text-left text-[11px] uppercase tracking-wide text-muted">
                    <th className="py-2">Tier</th><th>Low</th><th>Typical</th><th>High</th><th>Group total</th></tr></thead>
                  <tbody>
                    {res.tiers.map((t) => (
                      <tr key={t.Tier} className={`border-t border-sand-100 ${t.Tier === res.tier ? 'font-bold text-forest-800' : ''}`}>
                        <td className="py-2">{t.Tier}</td><td>{num(t['Low (per person)'])}</td><td>{num(t['Typical (per person)'])}</td>
                        <td>{num(t['High (per person)'])}</td><td>{num(t['Group total (typical)'])}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-xs text-muted">{res.disclaimer}</p>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
