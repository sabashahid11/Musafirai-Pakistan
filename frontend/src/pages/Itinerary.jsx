import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { CalendarDays, Copy, Download, Info, Lightbulb, Loader2, Moon, Repeat, MessageCircle, Sun, Sunrise } from 'lucide-react'
import { ChipGroup, DestImage, DestinationSelect, ErrorBox, Field, PageHeader, Segmented, Stepper } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useStored } from '../lib/hooks'
import { DEFAULT_PROFILE } from './Plan'

const SLOTS = [
  { key: 'morning', label: 'Morning', icon: Sunrise },
  { key: 'afternoon', label: 'Afternoon', icon: Sun },
  { key: 'evening', label: 'Evening', icon: Moon },
]

export default function Itinerary() {
  const { all, meta } = useAppData()
  const [params] = useSearchParams()
  const [profile] = useStored('musafir-profile', DEFAULT_PROFILE)
  const [f, setF] = useState({
    destination_id: params.get('d') || all[0]?.id, days: Math.min(profile.days, 7), travellers: profile.travellers,
    traveller_type: profile.traveller_type, budget_pp: profile.budget_pp, tier: profile.tier,
    interests: profile.activities, month: profile.month, pace: 'Balanced', notes: '',
  })
  const [res, setRes] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const up = (k) => (v) => setF((s) => ({ ...s, [k]: v }))
  const dest = all.find((d) => d.id === f.destination_id)

  const run = async (e) => {
    e.preventDefault()
    setBusy(true); setError(null); setRes(null)
    try { setRes(await api.itinerary({ ...f, month: f.month || null })) } catch (err) { setError(err) } finally { setBusy(false) }
  }

  const download = () => {
    const blob = new Blob([res.markdown], { type: 'text/markdown' })
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: `${res.destination_id}-itinerary.md` })
    a.click(); URL.revokeObjectURL(a.href)
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="AI itinerary" subtitle="Gemini writes a day-by-day plan using only the facts in our destination data." />
      <div className="grid gap-8 lg:grid-cols-[380px_1fr]">
        <form onSubmit={run} className="card space-y-4 p-5 lg:sticky lg:top-24 lg:self-start">
          {dest && <DestImage title={dest.wiki_title} env={dest.environment} className="-mx-5 -mt-5 mb-2 h-32 rounded-t-3xl" />}
          <Field label="Destination"><DestinationSelect value={f.destination_id} onChange={up('destination_id')} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Days"><Stepper value={f.days} onChange={up('days')} max={14} /></Field>
            <Field label="Travellers"><Stepper value={f.travellers} onChange={up('travellers')} max={30} /></Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Month">
              <select className="field" value={f.month} onChange={(e) => up('month')(e.target.value)}>
                <option value="">Flexible</option>{meta.months.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Field>
            <Field label="Group">
              <select className="field" value={f.traveller_type} onChange={(e) => up('traveller_type')(e.target.value)}>
                {meta.traveller_types.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Pace"><Segmented options={['Relaxed', 'Balanced', 'Packed']} value={f.pace} onChange={up('pace')} /></Field>
          <Field label="Interests"><ChipGroup options={dest?.activities || meta.activities} value={f.interests} onChange={up('interests')} /></Field>
          <Field label="Anything else? (optional)">
            <textarea className="field min-h-20" maxLength={300} value={f.notes} onChange={(e) => up('notes')(e.target.value)}
              placeholder="e.g. travelling with grandparents, love photography at sunrise" />
          </Field>
          <button className="btn btn-primary w-full" disabled={busy || !f.destination_id}>
            {busy ? <><Loader2 className="h-4 w-4 animate-spin" /> Planning your days…</> : <><MessageCircle className="h-4 w-4" /> Generate itinerary</>}
          </button>
        </form>

        <div>
          <ErrorBox error={error} />
          {!res && !busy && !error && (
            <div className="card grid min-h-72 place-items-center p-10 text-center">
              <div>
                <CalendarDays className="mx-auto h-10 w-10 text-forest-300" />
                <p className="mt-3 font-semibold">Your itinerary will appear here</p>
                <p className="mt-1 text-sm text-muted">Includes the live weather forecast when available.</p>
              </div>
            </div>
          )}
          {busy && (
            <div className="space-y-4">{Array.from({ length: 3 }).map((_, i) => <div key={i} className="skeleton h-40 rounded-3xl" />)}</div>
          )}
          {res && (
            <div className="space-y-5 rise">
              <div className="card p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${res.source === 'template' ? 'bg-sand-100 text-muted' : 'bg-forest-50 text-forest-800'}`}>
                      {res.source === 'template' ? 'Template plan' : <><MessageCircle className="h-3 w-3" /> Written by Gemini</>}
                    </span>
                    <h2 className="mt-2 text-2xl font-bold">{res.title}</h2>
                    {res.summary && <p className="mt-1 text-sm text-muted">{res.summary}</p>}
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => navigator.clipboard?.writeText(res.markdown)} className="btn btn-ghost !px-3 !py-2" title="Copy"><Copy className="h-4 w-4" /></button>
                    <button onClick={download} className="btn btn-soft !py-2"><Download className="h-4 w-4" /> Download</button>
                  </div>
                </div>
                {res.fallback_reason && (
                  <p className="mt-3 flex gap-2 rounded-2xl bg-amber-50 px-3 py-2 text-xs text-amber-900"><Info className="h-3.5 w-3.5 shrink-0" /> AI unavailable ({res.fallback_reason}), so this is a template plan.</p>
                )}
                {res.warnings?.map((w) => <p key={w} className="mt-2 text-xs text-amber-800">{w}</p>)}
              </div>

              <ol className="relative space-y-4 border-l-2 border-dashed border-forest-200 pl-6">
                {res.days.map((d) => (
                  <li key={d.day} className="relative">
                    <span className="absolute -left-[37px] top-4 grid h-7 w-7 place-items-center rounded-full bg-forest-700 text-xs font-bold text-white">{d.day}</span>
                    <div className="card p-5">
                      <h3 className="font-bold">Day {d.day}{d.theme ? `: ${d.theme}` : ''}</h3>
                      <div className="mt-3 grid gap-3 md:grid-cols-3">
                        {SLOTS.map((s) => (
                          <div key={s.key} className="rounded-2xl bg-sand-50 p-3">
                            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-forest-700"><s.icon className="h-3.5 w-3.5" /> {s.label}</div>
                            <p className="mt-1 text-sm">{d[s.key]}</p>
                          </div>
                        ))}
                      </div>
                      {d.tips?.length > 0 && <ul className="mt-3 space-y-1 text-xs text-muted">{d.tips.map((t) => <li key={t} className="flex gap-1.5"><Lightbulb className="h-3.5 w-3.5 shrink-0 text-sun" /> {t}</li>)}</ul>}
                    </div>
                  </li>
                ))}
              </ol>

              <div className="grid gap-4 md:grid-cols-2">
                {res.alternatives?.length > 0 && (
                  <div className="card p-5"><h3 className="flex items-center gap-2 font-bold"><Repeat className="h-4 w-4" /> If plans change</h3>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{res.alternatives.map((a) => <li key={a}>{a}</li>)}</ul></div>
                )}
                {res.planning_tips?.length > 0 && (
                  <div className="card p-5"><h3 className="flex items-center gap-2 font-bold"><Lightbulb className="h-4 w-4" /> Planning tips</h3>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{res.planning_tips.map((a) => <li key={a}>{a}</li>)}</ul></div>
                )}
              </div>
              <p className="text-xs text-muted">{meta.safety_disclaimer}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
