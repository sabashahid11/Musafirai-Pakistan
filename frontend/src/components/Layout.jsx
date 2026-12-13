import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  BarChart3, CalendarDays, CloudSun, Compass, Home, Map, Menu, Scale, MessageCircle, Target, Wallet, X,
} from 'lucide-react'

export const NAV = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/explore', label: 'Explore', icon: Compass },
  { to: '/plan', label: 'Plan for me', icon: Target },
  { to: '/itinerary', label: 'Itinerary', icon: CalendarDays },
  { to: '/budget', label: 'Budget', icon: Wallet },
  { to: '/weather', label: 'Weather', icon: CloudSun },
  { to: '/map', label: 'Map', icon: Map },
  { to: '/compare', label: 'Compare', icon: Scale },
  { to: '/insights', label: 'Insights', icon: BarChart3 },
]

const TABS = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/explore', label: 'Explore', icon: Compass },
  { to: '/assistant', label: 'Ask AI', icon: MessageCircle },
  { to: '/itinerary', label: 'Itinerary', icon: CalendarDays },
  { to: '/map', label: 'Map', icon: Map },
]

export function Logo({ light = false }) {
  return (
    <Link to="/" className="flex items-center gap-2">
      <img src="/logo.png" alt="Musafir logo" className="h-10 w-10 rounded-xl object-cover" />
      <span className={`text-lg font-extrabold tracking-tight ${light ? 'text-white' : 'text-ink'}`}>
        Musafir
      </span>
    </Link>
  )
}

export default function Layout() {
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  const isChat = pathname.startsWith('/assistant')

  return (
    <div className="min-h-screen pb-20 lg:pb-0">
      <header className="sticky top-0 z-[1000] border-b border-sand-200 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-4 sm:px-6">
          <Logo />
          <nav className="ml-6 hidden items-center gap-1 lg:flex">
            {NAV.slice(1).map((n) => (
              <NavLink key={n.to} to={n.to} end={n.end}
                className={({ isActive }) => `rounded-xl px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-forest-50 text-forest-800' : 'text-muted hover:text-ink'}`}>
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <Link to="/assistant" className="btn btn-primary hidden !py-2.5 sm:inline-flex">
              <MessageCircle className="h-4 w-4" /> Ask MusafirAI
            </Link>
            <button className="grid h-10 w-10 place-items-center rounded-xl border border-sand-200 lg:hidden"
              onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-5 w-5" /></button>
          </div>
        </div>
      </header>

      {open && (
        <div className="fixed inset-0 z-[2000] bg-black/30 lg:hidden" onClick={() => setOpen(false)}>
          <div className="absolute right-0 top-0 h-full w-72 bg-white p-5 shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="mb-6 flex items-center justify-between">
              <Logo />
              <button onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
            </div>
            <nav className="space-y-1">
              {[...NAV, { to: '/assistant', label: 'Ask MusafirAI', icon: MessageCircle }].map((n) => (
                <NavLink key={n.to} to={n.to} end={n.end} onClick={() => setOpen(false)}
                  className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium ${isActive ? 'bg-forest-50 text-forest-800' : 'text-ink hover:bg-sand-100'}`}>
                  <n.icon className="h-4 w-4" /> {n.label}
                </NavLink>
              ))}
            </nav>
          </div>
        </div>
      )}

      <main key={pathname}><Outlet /></main>

      {!isChat && (
        <footer className="mt-16 border-t border-sand-200 bg-white">
          <div className="mx-auto flex max-w-7xl flex-col gap-3 px-6 py-8 text-xs text-muted sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3"><Logo /><span>Data Science Lab project · Fall 2026</span></div>
            <p className="max-w-xl">Costs, seasons and scores are curated estimates. Photos from Wikimedia Commons; weather by Open-Meteo; maps © OpenStreetMap contributors. Always check local conditions before you travel.</p>
          </div>
        </footer>
      )}

      {/* Mobile tab bar */}
      <nav className="fixed inset-x-0 bottom-0 z-[1000] border-t border-sand-200 bg-white/95 backdrop-blur lg:hidden">
        <div className="mx-auto grid max-w-md grid-cols-5">
          {TABS.map((t) => (
            <NavLink key={t.to} to={t.to} end={t.end}
              className={({ isActive }) => `flex flex-col items-center gap-0.5 py-2.5 text-[10px] font-semibold ${isActive ? 'text-forest-700' : 'text-muted'}`}>
              <t.icon className="h-5 w-5" /> {t.label}
            </NavLink>
          ))}
        </div>
      </nav>
    </div>
  )
}
