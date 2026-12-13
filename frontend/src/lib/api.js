// Tiny API client. In development Vite proxies /api to FastAPI (see vite.config.js).
// If the frontend is hosted separately (e.g. Vercel), set VITE_API_URL to the backend URL.
const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

async function request(path, options = {}) {
  const res = await fetch(`${BASE}/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  let data = null
  try { data = await res.json() } catch { /* empty body */ }
  if (!res.ok) {
    const detail = data?.detail
    const msg = typeof detail === 'string' ? detail
      : Array.isArray(detail) ? detail.map((d) => d.msg).join(', ')
      : `Request failed (${res.status})`
    throw new Error(msg)
  }
  return data
}

const qs = (params) => {
  const s = new URLSearchParams()
  Object.entries(params || {}).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') s.set(k, v) })
  const str = s.toString()
  return str ? `?${str}` : ''
}

export const api = {
  meta: () => request('/meta'),
  destinations: (params) => request(`/destinations${qs(params)}`),
  destination: (id) => request(`/destinations/${encodeURIComponent(id)}`),
  places: (id) => request(`/destinations/${encodeURIComponent(id)}/places`),
  recommend: (body) => request('/recommend', { method: 'POST', body: JSON.stringify(body) }),
  budget: (body) => request('/budget', { method: 'POST', body: JSON.stringify(body) }),
  weather: (id, days = 7) => request(`/weather/${encodeURIComponent(id)}${qs({ days })}`),
  itinerary: (body) => request('/itinerary', { method: 'POST', body: JSON.stringify(body) }),
  compare: (ids) => request(`/compare${qs({ ids: ids.join(',') })}`),
  insights: () => request('/insights'),
  map: () => request('/map'),
  chat: (messages) => request('/chat', { method: 'POST', body: JSON.stringify({ messages }) }),
}
