import { AlertTriangle, Droplets, Wind } from 'lucide-react'
import { api } from '../lib/api'
import { useAsync } from '../lib/hooks'
import { ErrorBox } from './ui'

export default function WeatherStrip({ id, days = 7, detailed = false }) {
  const { data, error, loading } = useAsync(() => api.weather(id, days), [id, days])
  if (loading) {
    return <div className="flex gap-3 overflow-hidden">{Array.from({ length: 7 }).map((_, i) => <div key={i} className="skeleton h-32 w-24 shrink-0 rounded-2xl" />)}</div>
  }
  if (error) return <ErrorBox>Weather is unavailable right now. {error.message}</ErrorBox>
  const temps = data.daily.flatMap((d) => [d.tmin_c, d.tmax_c]).filter((t) => t != null)
  const lo = Math.min(...temps), hi = Math.max(...temps), span = Math.max(hi - lo, 1)

  return (
    <div>
      <div className="no-scrollbar flex gap-3 overflow-x-auto pb-1">
        {data.daily.map((d) => {
          const day = new Date(d.date)
          return (
            <div key={d.date} className={`shrink-0 rounded-2xl border border-sand-200 bg-white p-3 text-center ${detailed ? 'w-32' : 'w-24'}`}>
              <div className="text-[11px] font-semibold text-muted">{day.toLocaleDateString('en-GB', { weekday: 'short' })}</div>
              <div className="text-[11px] text-muted">{day.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}</div>
              <div className="my-1.5 text-3xl" title={d.summary}>{d.icon}</div>
              <div className="text-sm font-bold">{Math.round(d.tmax_c)}° <span className="font-medium text-muted">{Math.round(d.tmin_c)}°</span></div>
              {/* temperature range bar */}
              <div className="relative mx-auto mt-1.5 h-1.5 w-16 rounded-full bg-sand-100">
                <div className="absolute h-1.5 rounded-full bg-gradient-to-r from-sky-400 to-orange-400"
                  style={{ left: `${((d.tmin_c - lo) / span) * 100}%`, width: `${Math.max(((d.tmax_c - d.tmin_c) / span) * 100, 6)}%` }} />
              </div>
              {detailed && (
                <div className="mt-2 space-y-0.5 text-[11px] text-muted">
                  <div className="truncate">{d.summary}</div>
                  <div className="flex items-center justify-center gap-1"><Droplets className="h-3 w-3" /> {d.rain_mm ?? 0} mm · {d.rain_prob_pct ?? 0}%</div>
                  <div className="flex items-center justify-center gap-1"><Wind className="h-3 w-3" /> {Math.round(d.wind_kmh ?? 0)} km/h</div>
                </div>
              )}
            </div>
          )
        })}
      </div>
      {data.alerts.length > 0 && (
        <div className="mt-3 space-y-2">
          {data.alerts.map((a) => (
            <div key={a} className="flex gap-2 rounded-2xl bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" /> {a}
            </div>
          ))}
        </div>
      )}
      <p className="mt-2 text-[11px] text-muted">{data.summary} {data.attribution}.</p>
    </div>
  )
}
