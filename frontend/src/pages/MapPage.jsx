import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import { Chip, DestImage, PageHeader } from '../components/ui'
import { useAppData } from '../lib/hooks'
import { num, shortName } from '../lib/format'

function FlyTo({ target }) {
  const map = useMap()
  useEffect(() => { if (target) map.flyTo([target.lat, target.lon], 9, { duration: 0.8 }) }, [target, map])
  return null
}

export default function MapPage() {
  const { all, meta } = useAppData()
  const [env, setEnv] = useState('')
  const [target, setTarget] = useState(null)
  const shown = useMemo(() => all.filter((d) => !env || d.env_tags.includes(env)), [all, env])

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <PageHeader title="Interactive map" subtitle={`${shown.length} destinations · colour = main landscape, size = popularity`} />
      <div className="no-scrollbar -mx-4 mb-4 flex gap-2 overflow-x-auto px-4 sm:mx-0 sm:px-0">
        <Chip active={!env} onClick={() => setEnv('')}>All</Chip>
        {meta.environments.map((e) => (
          <Chip key={e} active={env === e} onClick={() => setEnv(env === e ? '' : e)}>
            <i className="h-2.5 w-2.5 rounded-full" style={{ background: meta.env_colors[e] }} /> {e}
          </Chip>
        ))}
      </div>
      <div className="grid gap-5 lg:grid-cols-[1fr_320px]">
        <div className="card overflow-hidden p-2">
          <MapContainer center={[30.5, 70]} zoom={5} className="h-[62vh] min-h-[420px] w-full">
            <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            <FlyTo target={target} />
            {shown.map((d) => (
              <CircleMarker key={d.id} center={[d.lat, d.lon]} radius={5 + d.popularity * 1.6}
                pathOptions={{ color: '#fff', weight: 2, fillColor: meta.env_colors[d.environment], fillOpacity: 0.9 }}>
                <Popup>
                  <div className="w-52">
                    <p className="text-sm font-bold">{d.name}</p>
                    <p className="text-xs text-gray-500">{d.province} · {d.environment} · {d.accessibility} access</p>
                    <p className="mt-1 text-xs">~PKR {num(d.daily_cost_pp)} / person / day</p>
                    <Link to={`/destinations/${d.id}`} className="mt-1 inline-block text-xs font-semibold" style={{ color: '#1f5f3f' }}>Open →</Link>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>
        <div className="card max-h-[62vh] min-h-[420px] overflow-y-auto p-2">
          {shown.map((d) => (
            <button key={d.id} onClick={() => setTarget(d)}
              className={`flex w-full items-center gap-3 rounded-2xl p-2 text-left hover:bg-forest-50 ${target?.id === d.id ? 'bg-forest-50' : ''}`}>
              <DestImage title={d.wiki_title} env={d.environment} className="h-12 w-12 shrink-0 rounded-xl" />
              <span className="min-w-0">
                <span className="block truncate text-sm font-semibold">{shortName(d.name)}</span>
                <span className="block truncate text-xs text-muted">{d.province}</span>
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
