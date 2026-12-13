import { useEffect, useRef, useState } from 'react'

// Plotly is large, so it is loaded only on pages that show charts.
let plotlyPromise = null
const loadPlotly = () => (plotlyPromise ||= import('plotly.js-dist-min').then((m) => m.default || m))

/** Renders a Plotly figure JSON produced by the backend (src/charts.py). */
export default function Plot({ figure, height = 380, className = '' }) {
  const ref = useRef(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!figure || !ref.current) return
    let alive = true
    const el = ref.current
    loadPlotly().then((Plotly) => {
      if (!alive) return
      const layout = {
        ...figure.layout,
        height: figure.layout?.height || height,
        autosize: true,
        font: { family: 'Plus Jakarta Sans, sans-serif', color: '#17221b', size: 12 },
        title: { ...(figure.layout?.title || {}), font: { size: 15, color: '#17221b' }, x: 0.02 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        margin: { l: 10, r: 10, t: 50, b: 10, ...(figure.layout?.margin || {}) },
      }
      Plotly.react(el, figure.data, layout, { responsive: true, displaylogo: false, modeBarButtonsToRemove: ['lasso2d', 'select2d'] })
    }).catch((e) => setError(e))
    return () => { alive = false }
  }, [figure, height])

  useEffect(() => () => { if (ref.current && plotlyPromise) plotlyPromise.then((P) => ref.current && P.purge(ref.current)) }, [])

  if (error) return <p className="text-sm text-muted">Chart could not be loaded.</p>
  return <div ref={ref} className={`w-full ${className}`} style={{ minHeight: height }} />
}
