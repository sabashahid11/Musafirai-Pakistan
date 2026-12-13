import { Link, useNavigate, useParams } from 'react-router-dom'
import { CircleMarker, MapContainer, TileLayer } from 'react-leaflet'
import {
  ArrowLeft, CalendarDays, Info, MapPin, Mountain, Scale, MessageCircle, Star, Users, Wallet,
} from 'lucide-react'
import { MiniCard } from '../components/DestinationCard'
import SeasonStrip from '../components/SeasonStrip'
import WeatherStrip from '../components/WeatherStrip'
import { DestImage, ErrorBox, SectionTitle, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { useAppData, useAsync } from '../lib/hooks'
import { currentMonth, num, shortName, stayText } from '../lib/format'

export default function Destination() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { meta } = useAppData()
  const { data: d, error, loading } = useAsync(() => api.destination(id), [id])

  if (loading) return <Spinner />
  if (error) return <div className="mx-auto max-w-3xl p-6"><ErrorBox error={error} /></div>

  const stats = [
    { icon: Wallet, label: 'Typical cost', value: `PKR ${num(d.daily_cost_pp)}`, sub: 'per person / day' },
    { icon: CalendarDays, label: 'Suggested stay', value: stayText(d.min_days, d.ideal_days) },
    { icon: MapPin, label: 'Access', value: d.accessibility },
    { icon: Mountain, label: 'Elevation', value: `${num(d.elevation_m)} m` },
    { icon: Star, label: 'Popularity', value: `${d.popularity} / 5` },
  ]

  return (
    <div>
      <DestImage title={d.wiki_title} env={d.environment} className="h-72 sm:h-96" alt={d.name}>
        <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-black/20" />
        <div className="relative mx-auto flex h-full max-w-7xl flex-col justify-between px-4 pb-12 pt-5 sm:px-8">
          <button onClick={() => navigate(-1)} aria-label="Back"
            className="grid h-10 w-10 place-items-center rounded-full bg-white/90 backdrop-blur hover:bg-white"><ArrowLeft className="h-4 w-4" /></button>
          <div className="text-white">
            <div className="flex flex-wrap gap-1.5">
              {d.env_tags.map((t) => <span key={t} className="rounded-full bg-white/20 px-2.5 py-0.5 text-[11px] font-semibold backdrop-blur">{t}</span>)}
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-forest-800">{d.budget_category}</span>
            </div>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-5xl">{d.name}</h1>
            <p className="mt-1 text-sm text-white/85">{d.region}, {d.province}</p>
          </div>
        </div>
      </DestImage>

      <div className="mx-auto max-w-7xl px-4 sm:px-8">
        <div className="card relative -mt-6 grid grid-cols-2 gap-px overflow-hidden bg-sand-200 p-0 sm:grid-cols-5">
          {stats.map((s) => (
            <div key={s.label} className="bg-white p-4 last:col-span-2 sm:last:col-span-1">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-muted"><s.icon className="h-3.5 w-3.5" /> {s.label}</div>
              <div className="mt-1 font-bold">{s.value}</div>
              {s.sub && <div className="text-[11px] text-muted">{s.sub}</div>}
            </div>
          ))}
        </div>

        <div className="mt-8 grid gap-8 lg:grid-cols-[1fr_340px]">
          <div className="space-y-8">
            <section>
              <SectionTitle>About</SectionTitle>
              <p className="leading-relaxed text-ink/90">{d.description}</p>
              {d.travel_note && (
                <div className="mt-4 flex gap-3 rounded-2xl bg-forest-50 p-4 text-sm text-forest-900">
                  <Info className="mt-0.5 h-4 w-4 shrink-0" /> {d.travel_note}
                </div>
              )}
            </section>

            <section>
              <SectionTitle>Highlights</SectionTitle>
              <div className="grid gap-2 sm:grid-cols-2">
                {d.attractions.map((a) => (
                  <div key={a} className="flex items-center gap-3 rounded-2xl border border-sand-200 bg-white px-4 py-3 text-sm font-medium">
                    <span className="grid h-8 w-8 place-items-center rounded-xl bg-forest-50 text-forest-700"><MapPin className="h-4 w-4" /></span> {a}
                  </div>
                ))}
              </div>
            </section>

            <section className="grid gap-6 sm:grid-cols-2">
              <div>
                <SectionTitle>Things to do</SectionTitle>
                <div className="flex flex-wrap gap-2">{d.activities.map((a) => <span key={a} className="chip border-sand-200 bg-white">{a}</span>)}</div>
              </div>
              <div>
                <SectionTitle>Good for</SectionTitle>
                <div className="flex flex-wrap gap-2">{d.suits.map((a) => <span key={a} className="chip border-forest-200 bg-forest-50 text-forest-800"><Users className="h-3 w-3" /> {a}</span>)}</div>
              </div>
            </section>

            <section>
              <SectionTitle>When to go</SectionTitle>
              <SeasonStrip best={d.best_months} poor={d.poor_months} highlight={currentMonth()} />
            </section>

            <section>
              <SectionTitle action={<Link to={`/weather?d=${d.id}`} className="text-sm font-semibold text-forest-700">16-day forecast</Link>}>Weather this week</SectionTitle>
              <WeatherStrip id={d.id} />
            </section>
          </div>

          <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
            <div className="card space-y-2 p-4">
              <h3 className="mb-1 font-bold">Plan this trip</h3>
              <Link to={`/itinerary?d=${d.id}`} className="btn btn-primary w-full"><CalendarDays className="h-4 w-4" /> Generate my itinerary</Link>
              <Link to={`/budget?d=${d.id}`} className="btn btn-soft w-full"><Wallet className="h-4 w-4" /> Estimate budget</Link>
              <Link to={`/compare?ids=${d.id}`} className="btn btn-ghost w-full"><Scale className="h-4 w-4" /> Compare with others</Link>
              <Link to={`/assistant?q=${encodeURIComponent(`I'm thinking about ${d.name}. Is it a good idea for my trip, and what should I know?`)}`}
                className="btn btn-ghost w-full"><MessageCircle className="h-4 w-4" /> Ask MusafirAI about it</Link>
            </div>
            <div className="card overflow-hidden p-2">
              <MapContainer center={[d.lat, d.lon]} zoom={8} scrollWheelZoom={false} className="h-56 w-full">
                <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                <CircleMarker center={[d.lat, d.lon]} radius={10} pathOptions={{ color: '#fff', weight: 3, fillColor: meta.env_colors[d.environment] || '#1f5f3f', fillOpacity: 1 }} />
              </MapContainer>
              <p className="px-2 py-1.5 text-[11px] text-muted">Approximate location ({d.lat.toFixed(2)}, {d.lon.toFixed(2)})</p>
            </div>
          </aside>
        </div>

        <section className="mt-12">
          <SectionTitle>If you like {shortName(d.name)}</SectionTitle>
          <div className="no-scrollbar -mx-4 flex gap-4 overflow-x-auto px-4 pb-2">{d.similar.map((s) => <MiniCard key={s.id} d={s} />)}</div>
        </section>
        <section className="mt-8">
          <SectionTitle>Similar, but quieter</SectionTitle>
          <div className="no-scrollbar -mx-4 flex gap-4 overflow-x-auto px-4 pb-2">{d.similar_quieter.map((s) => <MiniCard key={s.id} d={s} />)}</div>
        </section>
      </div>
    </div>
  )
}
