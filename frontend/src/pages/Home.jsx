import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight, BarChart3, CalendarDays, ChevronDown, CloudSun, Map, MapPin, Scale, Search, MessageCircle, Target, Users, Wallet,
} from 'lucide-react'
import { HERO_TITLE } from '../App'
import DestinationCard, { MiniCard } from '../components/DestinationCard'
import { DestImage, SectionTitle } from '../components/ui'
import { useAppData } from '../lib/hooks'
import { currentMonth, shortName } from '../lib/format'

const FEATURES = [
  { to: '/plan', icon: Target, title: 'Plan for me', text: 'Ranked matches for your budget, month and interests.' },
  { to: '/itinerary', icon: CalendarDays, title: 'Itinerary', text: 'A day-by-day plan written by Gemini from our data.' },
  { to: '/budget', icon: Wallet, title: 'Budget estimator', text: 'Stay, food, transport and activities in PKR.' },
  { to: '/weather', icon: CloudSun, title: 'Weather', text: 'Live 16-day forecasts with travel alerts.' },
  { to: '/map', icon: Map, title: 'Interactive map', text: 'Every destination on an OpenStreetMap map.' },
  { to: '/compare', icon: Scale, title: 'Compare', text: 'Put up to four places side by side.' },
  { to: '/insights', icon: BarChart3, title: 'Data insights', text: 'The analysis behind the recommendations.' },
]

const PROMPTS = [
  'Cheap 3-day trip with friends in March, under 25k each',
  'Quiet lake for a couple in July',
  'Family trip to the mountains with easy roads',
]

export default function Home() {
  const { all, meta } = useAppData()
  const navigate = useNavigate()
  const month = currentMonth()
  const [q, setQ] = useState('')
  const [focus, setFocus] = useState(false)
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [people, setPeople] = useState(2)

  const suggestions = useMemo(() => {
    const s = q.trim().toLowerCase()
    if (!s) return []
    return all.filter((d) => `${d.name} ${d.region} ${d.province}`.toLowerCase().includes(s)).slice(0, 6)
  }, [q, all])

  const inSeason = all.filter((d) => d.best_months.includes(month)).slice(0, 8)
  const gems = [...all].sort((a, b) => a.popularity - b.popularity || a.daily_cost_pp - b.daily_cost_pp).slice(0, 3)

  const search = (e) => {
    e?.preventDefault()
    const exact = all.find((d) => d.name.toLowerCase() === q.trim().toLowerCase())
    if (exact) return navigate(`/destinations/${exact.id}`)
    const p = new URLSearchParams()
    if (q.trim()) p.set('q', q.trim())
    if (from) p.set('from', from)
    if (to) p.set('to', to)
    p.set('people', people)
    navigate(`/explore?${p}`)
  }

  return (
    <div>
      {/* ---------------------------------------------------------------- hero */}
      <section className="relative">
        <DestImage title={HERO_TITLE} env="Mountains" className="h-[440px] sm:h-[520px] lg:h-[560px] lg:rounded-b-[3rem]">
          <div className="absolute inset-0 bg-gradient-to-b from-black/45 via-black/10 to-black/35" />
          <div className="relative mx-auto flex h-full max-w-7xl flex-col px-5 pt-10 sm:px-8 lg:pt-16">
            <span className="w-fit rounded-full bg-white/20 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-white backdrop-blur">
              Pakistan · {meta.destination_count} destinations
            </span>
            <h1 className="mt-5 max-w-xl text-4xl font-extrabold leading-[1.1] tracking-tight text-white drop-shadow sm:text-5xl lg:text-6xl">
              Your travel plans, sorted with us!
            </h1>
            <p className="mt-4 max-w-md text-sm text-white/90 sm:text-base">
              From Hunza's peaks to Gwadar's coast: find the right place for your budget, dates and crowd, then let your AI-powered plan the days.
            </p>
          </div>
        </DestImage>

        {/* search card (overlaps the hero, like the mockup) */}
        <div className="relative z-10 mx-auto -mt-36 max-w-7xl px-4 sm:-mt-44 sm:px-8">
          <form onSubmit={search} className="card ml-auto max-w-xl p-5 sm:p-6 lg:-mt-64 lg:mr-0">
            <h2 className="text-lg font-bold">Choose your next adventure</h2>
            <div className="relative mt-4">
              <span className="label">Destination</span>
              <div className="flex items-center gap-2 rounded-2xl border border-forest-300 bg-forest-50/60 px-4 py-3 focus-within:ring-4 focus-within:ring-forest-100">
                <Search className="h-4 w-4 text-forest-700" />
                <input value={q} onChange={(e) => setQ(e.target.value)} onFocus={() => setFocus(true)}
                  onBlur={() => setTimeout(() => setFocus(false), 150)}
                  placeholder="Skardu, Hunza, a lake, a fort…" className="w-full bg-transparent text-sm font-medium outline-none placeholder:text-muted" />
              </div>
              {focus && suggestions.length > 0 && (
                <div className="card absolute inset-x-0 top-full z-20 mt-2 overflow-hidden p-1">
                  {suggestions.map((d) => (
                    <button type="button" key={d.id} onMouseDown={() => navigate(`/destinations/${d.id}`)}
                      className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm hover:bg-forest-50">
                      <MapPin className="h-4 w-4 text-forest-600" />
                      <span className="font-medium">{d.name}</span>
                      <span className="ml-auto text-xs text-muted">{d.province}</span>
                    </button>
                  ))}
                </div>
              )}
              <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-muted">
                Try
                {['Hunza', 'Skardu', 'Neelum', 'Lakes', 'Fort'].map((t) => (
                  <button type="button" key={t} onClick={() => setQ(t)}
                    className="rounded-full border border-sand-200 bg-white px-2.5 py-0.5 hover:border-forest-300">{t}</button>
                ))}
              </div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <label className={`rounded-2xl border px-4 py-2.5 ${from ? 'border-forest-300 bg-forest-50/60' : 'border-sand-200'}`}>
                <span className="label !mb-0.5">Departure</span>
                <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} className="w-full bg-transparent text-sm font-medium outline-none" />
              </label>
              <label className="rounded-2xl border border-sand-200 px-4 py-2.5">
                <span className="label !mb-0.5">Return · optional</span>
                <input type="date" value={to} min={from || undefined} onChange={(e) => setTo(e.target.value)} className="w-full bg-transparent text-sm font-medium outline-none" />
              </label>
            </div>
            <label className="mt-3 flex items-center gap-3 rounded-2xl border border-sand-200 px-4 py-3">
              <Users className="h-4 w-4 text-muted" />
              <select value={people} onChange={(e) => setPeople(+e.target.value)} className="w-full appearance-none bg-transparent text-sm font-medium outline-none">
                {Array.from({ length: 12 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n} {n === 1 ? 'traveller' : 'travellers'}</option>)}
              </select>
              <ChevronDown className="h-4 w-4 text-muted" />
            </label>
            <button className="btn btn-primary mt-4 w-full !py-3.5 text-base">Search <ArrowRight className="h-4 w-4" /></button>
          </form>
        </div>
      </section>

      <div className="mx-auto max-w-7xl space-y-14 px-4 pt-10 sm:px-8">
        {/* ---------------------------------------------------------------- in season */}
        <section>
          <SectionTitle action={<Link to={`/explore?month=${month}`} className="text-sm font-semibold text-forest-700">See all in {month}</Link>}>
            A breath of fresh air <span className="font-medium text-muted">· great in {month}</span>
          </SectionTitle>
          <div className="no-scrollbar -mx-4 flex gap-4 overflow-x-auto px-4 pb-2 sm:-mx-8 sm:px-8">
            {inSeason.map((d) => <MiniCard key={d.id} d={d} />)}
          </div>
        </section>

        {/* ---------------------------------------------------------------- Travel Assistant banner */}
        <section className="relative overflow-hidden rounded-[2rem] bg-forest-800 p-6 text-white sm:p-10">
          <div className="absolute -right-16 -top-16 h-64 w-64 rounded-full bg-forest-600/40" />
          <div className="absolute -bottom-24 right-24 h-56 w-56 rounded-full bg-forest-700/60" />
          <div className="relative grid gap-6 lg:grid-cols-[1.2fr_1fr] lg:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold">
                <MessageCircle className="h-3.5 w-3.5 text-sun" /> travel agent
              </span>
              <h2 className="mt-3 text-2xl font-extrabold sm:text-3xl">Just tell MusafirAI what you want.</h2>
              <p className="mt-2 max-w-lg text-sm text-white/80">
                It searches our destination data, ranks options, checks the live weather and estimates the budget, then explains its picks. It won't make up places or prices.
              </p>
            </div>
            <div className="space-y-2">
              {PROMPTS.map((p) => (
                <button key={p} onClick={() => navigate(`/assistant?q=${encodeURIComponent(p)}`)}
                  className="flex w-full items-center justify-between gap-3 rounded-2xl bg-white/10 px-4 py-3 text-left text-sm font-medium transition hover:bg-white/20">
                  “{p}” <ArrowRight className="h-4 w-4 shrink-0" />
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* ---------------------------------------------------------------- tools */}
        <section>
          <SectionTitle>Everything you need to plan</SectionTitle>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {FEATURES.map((f) => (
              <Link key={f.to} to={f.to} className="card group p-4 transition hover:-translate-y-0.5 hover:border-forest-300 sm:p-5">
                <span className="grid h-10 w-10 place-items-center rounded-2xl bg-forest-50 text-forest-700 group-hover:bg-forest-700 group-hover:text-white">
                  <f.icon className="h-5 w-5" />
                </span>
                <h3 className="mt-3 font-bold">{f.title}</h3>
                <p className="mt-1 text-xs text-muted">{f.text}</p>
              </Link>
            ))}
            <Link to="/assistant" className="card group flex flex-col justify-between bg-forest-50 p-4 sm:p-5">
              <MessageCircle className="h-5 w-5 text-forest-700" />
              <span className="mt-3 font-bold text-forest-800">Ask MusafirAI →</span>
            </Link>
          </div>
        </section>

        {/* ---------------------------------------------------------------- gems */}
        <section>
          <SectionTitle action={<Link to="/explore?sort=hidden" className="text-sm font-semibold text-forest-700">More hidden gems</Link>}>
            Hidden gems
          </SectionTitle>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {gems.map((d) => <DestinationCard key={d.id} d={d} month={month} />)}
          </div>
          <p className="mt-3 text-xs text-muted">Less-visited places in our data, e.g. {gems.map((d) => shortName(d.name)).join(', ')}.</p>
        </section>
      </div>
    </div>
  )
}
