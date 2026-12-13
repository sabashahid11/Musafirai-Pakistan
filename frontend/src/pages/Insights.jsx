import Plot from '../components/Plot'
import { ErrorBox, PageHeader, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { useAsync } from '../lib/hooks'
import { num } from '../lib/format'

const CHARTS = [
  ['environment', 'What kinds of places are in the data?', 360, ''],
  ['province', 'Coverage across provinces', 360, ''],
  ['season', 'When is each landscape at its best?', 380, 'lg:col-span-2'],
  ['cost', 'How much does a day cost in each province?', 400, ''],
  ['popularity_cost', 'Are popular places more expensive?', 400, ''],
  ['geo', 'Where are the destinations?', 520, 'lg:col-span-2'],
]

export default function Insights() {
  const { data, error, loading } = useAsync(() => api.insights(), [])
  if (loading) return <Spinner label="Crunching the numbers…" />

  const report = data?.cleaning_report || {}
  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Data insights" subtitle="Exploratory analysis of the curated destination dataset behind the recommender." />
      <ErrorBox error={error} />
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {[
              ['Destinations', data.stats.destinations],
              ['Provinces & regions', data.stats.provinces],
              ['Activity types', data.stats.activities],
              ['Median cost / person / day', `PKR ${num(data.stats.median_daily_cost)}`],
            ].map(([l, v]) => (
              <div key={l} className="card p-5"><p className="label">{l}</p><p className="text-2xl font-extrabold text-forest-800">{v}</p></div>
            ))}
          </div>
          <div className="mt-6 grid gap-5 lg:grid-cols-2">
            {CHARTS.map(([key, title, h, span]) => (
              <div key={key} className={`card p-4 ${span}`}>
                <h3 className="px-1 font-bold">{title}</h3>
                <Plot figure={{ ...data.charts[key], layout: { ...data.charts[key].layout, title: undefined, margin: { t: 20 } } }} height={h} />
              </div>
            ))}
          </div>
          {Object.keys(report).length > 0 && (
            <details className="card mt-6 p-5">
              <summary className="cursor-pointer font-bold">Data cleaning report</summary>
              <pre className="mt-3 overflow-x-auto rounded-2xl bg-sand-50 p-4 text-xs">{JSON.stringify(report, null, 2)}</pre>
            </details>
          )}
        </>
      )}
    </div>
  )
}
