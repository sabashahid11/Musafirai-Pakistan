import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import SeasonStrip from '../components/SeasonStrip'
import WeatherStrip from '../components/WeatherStrip'
import { DestImage, DestinationSelect, Field, PageHeader, Segmented } from '../components/ui'
import { useAppData } from '../lib/hooks'
import { currentMonth } from '../lib/format'

export default function Weather() {
  const { all } = useAppData()
  const [params, setParams] = useSearchParams()
  const id = params.get('d') || all[0]?.id
  const [days, setDays] = useState(7)
  const dest = all.find((d) => d.id === id)

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Weather" subtitle="Live forecasts from Open-Meteo, adjusted for each destination's elevation." />
      <div className="card overflow-hidden">
        {dest && (
          <DestImage title={dest.wiki_title} env={dest.environment} className="h-40">
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
            <div className="absolute bottom-4 left-5 text-white">
              <h2 className="text-2xl font-bold">{dest.name}</h2>
              <Link to={`/destinations/${dest.id}`} className="text-xs text-white/85 underline">View destination</Link>
            </div>
          </DestImage>
        )}
        <div className="grid gap-4 p-5 sm:grid-cols-[1fr_260px]">
          <Field label="Destination"><DestinationSelect value={id} onChange={(v) => setParams({ d: v }, { replace: true })} /></Field>
          <Field label="Forecast length"><Segmented options={[{ value: 7, label: '7 days' }, { value: 16, label: '16 days' }]} value={days} onChange={setDays} /></Field>
        </div>
        <div className="space-y-6 px-5 pb-6">
          {id && <WeatherStrip id={id} days={days} detailed />}
          {dest && (
            <div>
              <h3 className="mb-2 font-bold">Typical season</h3>
              <SeasonStrip best={dest.best_months} highlight={currentMonth()} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
