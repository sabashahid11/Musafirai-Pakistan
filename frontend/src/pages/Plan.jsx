import { useState } from 'react'
import { AlertTriangle, CheckCircle2, ChevronDown, Loader2, Target } from 'lucide-react'
import DestinationCard from '../components/DestinationCard'
import { ChipGroup, ErrorBox, Field, PageHeader, Segmented, Stepper } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useStored } from '../lib/hooks'
import { pkr } from '../lib/format'

export const DEFAULT_PROFILE = {
  environments: [], activities: [], budget_pp: 40000, days: 4, travellers: 2, month: '',
  traveller_type: 'Friends', tier: 'Standard', discovery: 0.5, access_tolerance: 1,
  exclude_poor_season: true, strict_budget: false, weights: null,
}

export default function Plan() {
  const { meta } = useAppData()
  const [p, setP] = useStored('musafir-profile', DEFAULT_PROFILE)
  const [res, setRes] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [showWeights, setShowWeights] = useState(false)
  const up = (k) => (v) => setP((s) => ({ ...s, [k]: v }))
  const weights = p.weights || meta.default_weights

  const run = async (e) => {
    e?.preventDefault()
    setBusy(true); setError(null)
    try {
      setRes(await api.recommend({ ...p, month: p.month || null, top_k: 12 }))
      setTimeout(() => document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' }), 50)
    } catch (err) { setError(err) } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Plan for me" subtitle="Tell us about your trip; our recommender ranks every destination and explains why." />
      <div className="grid gap-8 lg:grid-cols-[400px_1fr]">
        <form onSubmit={run} className="card space-y-5 p-5 lg:sticky lg:top-24 lg:max-h-[calc(100vh-7rem)] lg:self-start lg:overflow-y-auto">
          <Field label="Landscapes you love"><ChipGroup options={meta.environments} value={p.environments} onChange={up('environments')} /></Field>
          <Field label="Things you want to do"><ChipGroup options={meta.activities} value={p.activities} onChange={up('activities')} /></Field>
          <Field label={`Budget per person: ${pkr(p.budget_pp)}`} hint="Whole stay, excluding travel to the destination">
            <input type="range" min={5000} max={250000} step={5000} value={p.budget_pp} onChange={(e) => up('budget_pp')(+e.target.value)} className="w-full accent-forest-700" />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Days"><Stepper value={p.days} onChange={up('days')} max={21} /></Field>
            <Field label="Travellers"><Stepper value={p.travellers} onChange={up('travellers')} max={30} /></Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Month">
              <select className="field" value={p.month} onChange={(e) => up('month')(e.target.value)}>
                <option value="">Flexible</option>
                {meta.months.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Field>
            <Field label="Travelling as">
              <select className="field" value={p.traveller_type} onChange={(e) => up('traveller_type')(e.target.value)}>
                {meta.traveller_types.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Field>
          </div>
          <Field label="Comfort level"><Segmented options={meta.comfort_tiers} value={p.tier} onChange={up('tier')} /></Field>
          <Field label="Popular classics ↔ hidden gems">
            <input type="range" min={0} max={1} step={0.1} value={p.discovery} onChange={(e) => up('discovery')(+e.target.value)} className="w-full accent-forest-700" />
            <div className="flex justify-between text-[11px] text-muted"><span>Famous spots</span><span>Off the beaten path</span></div>
          </Field>
          <Field label="Road / trek tolerance">
            <select className="field" value={p.access_tolerance} onChange={(e) => up('access_tolerance')(+e.target.value)}>
              {meta.access_tolerance.map((a) => <option key={a.value} value={a.value}>{a.label}</option>)}
            </select>
          </Field>
          <div className="space-y-2 text-sm">
            <label className="flex items-center gap-2"><input type="checkbox" className="accent-forest-700" checked={p.exclude_poor_season} onChange={(e) => up('exclude_poor_season')(e.target.checked)} /> Hide places that are off-season in my month</label>
            <label className="flex items-center gap-2"><input type="checkbox" className="accent-forest-700" checked={p.strict_budget} onChange={(e) => up('strict_budget')(e.target.checked)} /> Hide places well over my budget</label>
          </div>

          <div className="rounded-2xl bg-sand-50 p-3">
            <button type="button" onClick={() => setShowWeights((s) => !s)} className="flex w-full items-center justify-between text-xs font-semibold">
              Fine-tune what matters most <ChevronDown className={`h-4 w-4 transition ${showWeights ? 'rotate-180' : ''}`} />
            </button>
            {showWeights && (
              <div className="mt-3 space-y-2">
                {Object.entries(meta.weight_labels).map(([k, label]) => (
                  <label key={k} className="block text-xs">
                    <span className="flex justify-between"><span>{label}</span><span className="text-muted">{Math.round(weights[k] * 100)}</span></span>
                    <input type="range" min={0} max={0.5} step={0.01} value={weights[k]} className="w-full accent-forest-700"
                      onChange={(e) => up('weights')({ ...weights, [k]: +e.target.value })} />
                  </label>
                ))}
                <button type="button" className="text-xs font-semibold text-forest-700" onClick={() => up('weights')(null)}>Reset weights</button>
              </div>
            )}
          </div>

          <div className="flex gap-2">
            <button className="btn btn-primary flex-1" disabled={busy}>
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Target className="h-4 w-4" />} Find my destinations
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => { setP(DEFAULT_PROFILE); setRes(null) }}>Reset</button>
          </div>
        </form>

        <div id="results" className="scroll-mt-24">
          <ErrorBox error={error} />
          {!res && !error && (
            <div className="card grid h-full min-h-72 place-items-center p-10 text-center">
              <div>
                <Target className="mx-auto h-10 w-10 text-forest-300" />
                <p className="mt-3 font-semibold">Your matches will appear here</p>
                <p className="mt-1 text-sm text-muted">Pick a few preferences and press “Find my destinations”. Anything you leave empty is ignored.</p>
              </div>
            </div>
          )}
          {res && (
            <>
              <p className="mb-4 text-sm text-muted">{res.count} destinations scored · showing the top {res.results.length}. Price shown is the estimated whole-trip cost per person.</p>
              <div className="grid gap-5 md:grid-cols-2">
                {res.results.map((r) => (
                  <DestinationCard key={r.id} d={r} month={p.month || null} match={r.score} price={r.est_cost_pp} priceLabel="Est. trip / person"
                    footer={
                      <div className="mt-3 space-y-1 border-t border-sand-100 pt-3 text-xs">
                        {r.reasons.slice(0, 3).map((x) => <p key={x} className="flex gap-1.5 text-forest-800"><CheckCircle2 className="mt-px h-3.5 w-3.5 shrink-0" /> {x}</p>)}
                        {r.caveats.slice(0, 2).map((x) => <p key={x} className="flex gap-1.5 text-amber-800"><AlertTriangle className="mt-px h-3.5 w-3.5 shrink-0" /> {x}</p>)}
                      </div>
                    } />
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
