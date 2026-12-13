import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { SlidersHorizontal, X } from 'lucide-react'
import DestinationCard from '../components/DestinationCard'
import { Chip, ErrorBox, PageHeader, SkeletonCards } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useAsync } from '../lib/hooks'
import { monthOf } from '../lib/format'

const SORTS = [
  { value: 'popular', label: 'Recommended' },
  { value: 'price_asc', label: 'Price: low to high' },
  { value: 'price_desc', label: 'Price: high to low' },
  { value: 'hidden', label: 'Hidden gems first' },
  { value: 'name', label: 'A–Z' },
]

export default function Explore() {
  const { meta } = useAppData()
  const [params, setParams] = useSearchParams()
  const [showFilters, setShowFilters] = useState(false)

  const get = (k) => params.get(k) || ''
  const set = (k, v) => {
    const p = new URLSearchParams(params)
    if (v) p.set(k, v); else p.delete(k)
    setParams(p, { replace: true })
  }

  // ?month= filters the list; a departure date only labels cards as in/off season
  const month = get('month') || monthOf(get('from')) || ''
  const filters = {
    q: get('q'), environment: get('environment'), province: get('province'), budget: get('budget'),
    activity: get('activity'), month: get('month'), access: get('access'), sort: get('sort') || 'popular',
  }
  const { data, error, loading } = useAsync(() => api.destinations(filters), [JSON.stringify(filters)])

  const people = get('people')
  const date = get('from') ? new Date(get('from')).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : null
  const subtitle = [date, people && `${people} ${people === '1' ? 'traveller' : 'travellers'}`, !date && month && `Best in ${month}`]
    .filter(Boolean).join(' • ') || 'All destinations across Pakistan'
  const activeCount = ['province', 'budget', 'activity', 'access'].filter((k) => get(k)).length + (get('month') ? 1 : 0)

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title={`Explore ${filters.q ? filters.q.replace(/^\w/, (c) => c.toUpperCase()) : 'Pakistan'}`} subtitle={subtitle} />

      {/* chips row */}
      <div className="no-scrollbar -mx-4 flex items-center gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:px-0">
        <Chip active={!filters.environment} onClick={() => set('environment', '')}>All experiences</Chip>
        {meta.environments.map((e) => (
          <Chip key={e} active={filters.environment === e} onClick={() => set('environment', filters.environment === e ? '' : e)}>{e}</Chip>
        ))}
        <select value={filters.sort} onChange={(e) => set('sort', e.target.value)}
          className="chip appearance-none border-sand-200 bg-white pr-6 outline-none">
          {SORTS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
        <button onClick={() => setShowFilters((s) => !s)} aria-label="More filters"
          className={`chip ${showFilters || activeCount ? 'border-forest-700 text-forest-800' : 'border-sand-200 bg-white'}`}>
          <SlidersHorizontal className="h-3.5 w-3.5" /> Filters{activeCount ? ` (${activeCount})` : ''}
        </button>
      </div>

      {showFilters && (
        <div className="card mt-3 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5 rise">
          {[
            ['province', 'Province', meta.provinces],
            ['budget', 'Budget level', meta.budget_categories],
            ['activity', 'Activity', meta.activities],
            ['month', 'Best in month', meta.months],
            ['access', 'Access', meta.accessibility],
          ].map(([key, label, opts]) => (
            <label key={key}>
              <span className="label">{label}</span>
              <select className="field !py-2.5" value={key === 'month' ? get('month') : get(key)} onChange={(e) => set(key, e.target.value)}>
                <option value="">Any</option>
                {opts.map((o) => <option key={o} value={o}>{o}</option>)}
              </select>
            </label>
          ))}
          <div className="sm:col-span-2 lg:col-span-5 flex justify-end">
            <button className="btn btn-ghost !py-2 text-xs" onClick={() => setParams({}, { replace: true })}><X className="h-3.5 w-3.5" /> Clear all</button>
          </div>
        </div>
      )}

      <div className="mb-4 mt-6 flex items-center justify-between text-sm">
        <span className="font-semibold">{loading ? 'Searching…' : `${data?.count ?? 0} destinations`}</span>
        <span className="text-muted">PKR / person / day</span>
      </div>

      <ErrorBox error={error} />
      {loading ? <SkeletonCards /> : data?.count === 0 ? (
        <div className="card p-10 text-center">
          <p className="font-semibold">No destinations match these filters.</p>
          <button className="btn btn-soft mt-4" onClick={() => setParams({}, { replace: true })}>Clear filters</button>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {data?.results.map((d) => <DestinationCard key={d.id} d={d} month={month || null} />)}
        </div>
      )}
    </div>
  )
}
