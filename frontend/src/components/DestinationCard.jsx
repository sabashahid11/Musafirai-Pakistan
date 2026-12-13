import { CalendarCheck, Star } from 'lucide-react'
import { Link } from 'react-router-dom'
import { DestImage } from './ui'
import { num, shortName, stayText } from '../lib/format'

/** Big photo card, styled after the "Explore Skardu" mockup. */
export default function DestinationCard({ d, month, match, price, priceLabel = 'PKR / person / day', footer }) {
  const inSeason = month ? d.best_months?.includes(month) : null
  return (
    <Link to={`/destinations/${d.id}`}
      className="card group block overflow-hidden transition hover:-translate-y-0.5 hover:shadow-lg rise">
      <DestImage title={d.wiki_title} env={d.environment} className="h-44 sm:h-48" alt={d.name}>
        <div className="absolute inset-0 bg-gradient-to-t from-black/25 via-transparent to-transparent" />
        <span className={`absolute left-3 top-3 rounded-full px-3 py-1 text-[11px] font-semibold shadow-sm ${
          inSeason === false ? 'bg-white/90 text-muted' : 'bg-white text-forest-800'}`}>
          {inSeason === null ? d.environment : inSeason ? `Great in ${month}` : `Off-season in ${month}`}
        </span>
        <span title="Popularity (1–5)"
          className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold shadow-sm">
          <Star className="h-3 w-3 fill-sun text-sun" /> {d.popularity}.0
        </span>
        {match != null && (
          <span className="absolute bottom-3 left-3 rounded-full bg-forest-700 px-3 py-1 text-[11px] font-bold text-white shadow">
            {Math.round(match)}% match
          </span>
        )}
      </DestImage>
      <div className="p-4">
        <h3 className="text-[17px] font-bold leading-snug group-hover:text-forest-700">{shortName(d.name)}</h3>
        <p className="mt-1 line-clamp-1 text-xs text-muted">{d.description}</p>
        <div className="mt-3 flex items-end justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs text-muted">
            <CalendarCheck className="h-3.5 w-3.5" /> {d.province.replace('Islamabad Capital Territory', 'Islamabad')} • {stayText(d.min_days, d.ideal_days)}
          </span>
          <span className="text-right">
            <span className="block text-[10px] uppercase tracking-wide text-muted">{priceLabel}</span>
            <span className="text-base font-bold text-forest-800">{num(price ?? d.daily_cost_pp)}</span>
          </span>
        </div>
        {footer}
      </div>
    </Link>
  )
}

/** Compact horizontal card ("A breath of fresh air" row in the mockup). */
export function MiniCard({ d }) {
  return (
    <Link to={`/destinations/${d.id}`}
      className="card flex w-72 shrink-0 overflow-hidden transition hover:shadow-md sm:w-80">
      <DestImage title={d.wiki_title} env={d.environment} className="h-24 w-28 shrink-0" alt={d.name} />
      <div className="flex min-w-0 flex-col justify-center bg-forest-50/60 px-4 py-3">
        <h4 className="truncate font-bold">{shortName(d.name)}</h4>
        <p className="line-clamp-2 text-xs text-muted">{d.description}</p>
      </div>
    </Link>
  )
}
