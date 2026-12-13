import { AlertTriangle, ArrowLeft, Loader2, Mountain } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAppData } from '../lib/hooks'
import { ENV_GRADIENTS } from '../lib/format'

/** Destination photo from Wikipedia, with a coloured gradient fallback. */
export function DestImage({ title, env, className = '', children, alt = '' }) {
  const { images } = useAppData()
  const src = title ? images[title] : null
  return (
    <div className={`relative overflow-hidden bg-gradient-to-br ${ENV_GRADIENTS[env] || ENV_GRADIENTS.Mountains} ${className}`}>
      {src ? (
        <img src={src} alt={alt} loading="lazy" className="absolute inset-0 h-full w-full object-cover" />
      ) : (
        <Mountain className="absolute right-4 bottom-3 h-16 w-16 text-white/25" strokeWidth={1.25} />
      )}
      {children}
    </div>
  )
}

export function PageHeader({ title, subtitle, back = true, right }) {
  const navigate = useNavigate()
  return (
    <div className="flex items-start gap-3 mb-6">
      {back && (
        <button onClick={() => navigate(-1)} aria-label="Back"
          className="mt-0.5 grid h-10 w-10 shrink-0 place-items-center rounded-full border border-sand-200 bg-white hover:border-forest-300">
          <ArrowLeft className="h-4 w-4" />
        </button>
      )}
      <div className="min-w-0 flex-1">
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight">{title}</h1>
        {subtitle && <p className="text-sm text-muted mt-0.5">{subtitle}</p>}
      </div>
      {right}
    </div>
  )
}

export function Chip({ active, children, onClick, className = '' }) {
  return (
    <button type="button" onClick={onClick}
      className={`chip ${active ? 'border-forest-700 bg-forest-700 text-white' : 'border-sand-200 bg-white text-ink hover:border-forest-300'} ${className}`}>
      {children}
    </button>
  )
}

export function ChipGroup({ options, value, onChange, multi = true }) {
  const toggle = (o) => {
    if (multi) onChange(value.includes(o) ? value.filter((v) => v !== o) : [...value, o])
    else onChange(value === o ? null : o)
  }
  return (
    <div className="flex flex-wrap gap-2">
      {options.map((o) => (
        <Chip key={o} active={multi ? value.includes(o) : value === o} onClick={() => toggle(o)}>{o}</Chip>
      ))}
    </div>
  )
}

export function Segmented({ options, value, onChange }) {
  return (
    <div className="inline-flex w-full rounded-2xl bg-sand-100 p-1">
      {options.map((o) => {
        const v = typeof o === 'object' ? o.value : o
        const l = typeof o === 'object' ? o.label : o
        return (
          <button key={v} type="button" onClick={() => onChange(v)}
            className={`flex-1 rounded-xl px-3 py-2 text-xs font-semibold transition ${value === v ? 'bg-white text-forest-800 shadow-sm' : 'text-muted hover:text-ink'}`}>
            {l}
          </button>
        )
      })}
    </div>
  )
}

export function Stepper({ value, onChange, min = 1, max = 30, suffix = '' }) {
  return (
    <div className="flex items-center justify-between rounded-2xl border border-sand-200 bg-white px-2 py-1.5">
      <button type="button" onClick={() => onChange(Math.max(min, value - 1))}
        className="grid h-8 w-8 place-items-center rounded-xl bg-sand-100 text-lg font-semibold hover:bg-forest-100">−</button>
      <span className="text-sm font-semibold">{value}{suffix}</span>
      <button type="button" onClick={() => onChange(Math.min(max, value + 1))}
        className="grid h-8 w-8 place-items-center rounded-xl bg-sand-100 text-lg font-semibold hover:bg-forest-100">+</button>
    </div>
  )
}

export function Field({ label, children, hint }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  )
}

/** Native select of all destinations, grouped by province. */
export function DestinationSelect({ value, onChange, className = '' }) {
  const { all } = useAppData()
  const groups = {}
  all.forEach((d) => { (groups[d.province] ||= []).push(d) })
  return (
    <select className={`field ${className}`} value={value || ''} onChange={(e) => onChange(e.target.value)}>
      <option value="" disabled>Choose a destination…</option>
      {Object.entries(groups).map(([prov, items]) => (
        <optgroup key={prov} label={prov}>
          {items.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </optgroup>
      ))}
    </select>
  )
}

export function Spinner({ label = 'Loading…' }) {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </div>
  )
}

export function ErrorBox({ error, children }) {
  if (!error && !children) return null
  return (
    <div className="flex gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <div>{children || error?.message || String(error)}</div>
    </div>
  )
}

export function SkeletonCards({ n = 6 }) {
  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: n }).map((_, i) => (
        <div key={i} className="card overflow-hidden">
          <div className="skeleton h-44" />
          <div className="space-y-2 p-4">
            <div className="skeleton h-4 w-2/3 rounded" />
            <div className="skeleton h-3 w-1/2 rounded" />
          </div>
        </div>
      ))}
    </div>
  )
}

export function SectionTitle({ children, action }) {
  return (
    <div className="mb-3 flex items-end justify-between gap-3">
      <h2 className="text-lg font-bold">{children}</h2>
      {action}
    </div>
  )
}
