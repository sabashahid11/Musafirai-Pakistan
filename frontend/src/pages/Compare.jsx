import { useSearchParams } from 'react-router-dom'
import { Link } from 'react-router-dom'
import { Plus, X } from 'lucide-react'
import Plot from '../components/Plot'
import { DestImage, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useAsync } from '../lib/hooks'
import { monthsText, num, shortName, stayText } from '../lib/format'

const ROWS = [
  ['Province', (d) => d.province],
  ['Main landscape', (d) => d.environment],
  ['Budget level', (d) => d.budget_category],
  ['Typical cost / person / day', (d) => `PKR ${num(d.daily_cost_pp)}`],
  ['Access', (d) => d.accessibility],
  ['Best season', (d) => monthsText(d.best_months)],
  ['Avoid', (d) => monthsText(d.poor_months).replace('Year-round', '–')],
  ['Suggested stay', (d) => stayText(d.min_days, d.ideal_days)],
  ['Elevation', (d) => `${num(d.elevation_m)} m`],
  ['Popularity', (d) => '★'.repeat(d.popularity) + '☆'.repeat(5 - d.popularity)],
  ['Activities', (d) => d.activities.join(', ')],
  ['Good for', (d) => d.suits.join(', ')],
]

export default function Compare() {
  const { all } = useAppData()
  const [params, setParams] = useSearchParams()
  const ids = (params.get('ids') || '').split(',').filter(Boolean)
  const setIds = (next) => setParams(next.length ? { ids: next.join(',') } : {}, { replace: true })
  const { data, error, loading } = useAsync(
    () => (ids.length >= 2 ? api.compare(ids) : Promise.resolve(null)), [ids.join(',')])

  const picked = ids.map((i) => all.find((d) => d.id === i)).filter(Boolean)

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Compare destinations" subtitle="Pick two to four places to see them side by side." />
      <div className="flex flex-wrap items-center gap-2">
        {picked.map((d) => (
          <span key={d.id} className="chip border-forest-700 bg-forest-700 text-white">
            {shortName(d.name)} <button onClick={() => setIds(ids.filter((i) => i !== d.id))} aria-label={`Remove ${d.name}`}><X className="h-3.5 w-3.5" /></button>
          </span>
        ))}
        {ids.length < 4 && (
          <label className="chip border-dashed border-forest-300 bg-white">
            <Plus className="h-3.5 w-3.5" />
            <select value="" onChange={(e) => e.target.value && setIds([...ids, e.target.value])} className="bg-transparent outline-none">
              <option value="">Add destination</option>
              {all.filter((d) => !ids.includes(d.id)).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </label>
        )}
      </div>

      <div className="mt-6">
        {ids.length < 2 && <div className="card p-10 text-center text-sm text-muted">Add {2 - ids.length} more destination{ids.length === 1 ? '' : 's'} to compare.</div>}
        {loading && ids.length >= 2 && <Spinner />}
        <ErrorBox error={error} />
        {data && (
          <div className="space-y-6 rise">
            <div className="card overflow-x-auto">
              <table className="w-full min-w-[640px] text-sm">
                <thead>
                  <tr>
                    <th className="w-44 p-3" />
                    {data.destinations.map((d) => (
                      <th key={d.id} className="p-3 text-left align-top">
                        <DestImage title={d.wiki_title} env={d.environment} className="h-28 rounded-2xl" />
                        <Link to={`/destinations/${d.id}`} className="mt-2 block font-bold hover:text-forest-700">{d.name}</Link>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {ROWS.map(([label, fn]) => (
                    <tr key={label} className="border-t border-sand-100">
                      <td className="p-3 text-xs font-semibold uppercase tracking-wide text-muted">{label}</td>
                      {data.destinations.map((d) => <td key={d.id} className="p-3 align-top">{fn(d)}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card p-4"><Plot figure={data.radar} height={460} /></div>
          </div>
        )}
      </div>
    </div>
  )
}
