// Destination photos come from Wikipedia lead images (Wikimedia Commons, freely licensed).
// One batched request per 50 titles; results are cached in sessionStorage.
const CACHE_KEY = 'musafir-wiki-images-v1'

export async function fetchWikiImages(titles, size = 1200) {
  let cache = {}
  try { cache = JSON.parse(sessionStorage.getItem(CACHE_KEY) || '{}') } catch { /* ignore */ }
  const wanted = [...new Set(titles.filter(Boolean))].filter((t) => !(t in cache))

  for (let i = 0; i < wanted.length; i += 50) {
    const batch = wanted.slice(i, i + 50)
    const url = 'https://en.wikipedia.org/w/api.php?' + new URLSearchParams({
      action: 'query', format: 'json', origin: '*', prop: 'pageimages', piprop: 'thumbnail',
      pithumbsize: String(size), redirects: '1', titles: batch.join('|'),
    })
    try {
      const data = await (await fetch(url)).json()
      const q = data.query || {}
      // follow normalisation + redirects back to the title we asked for
      const forward = {}
      ;(q.normalized || []).forEach((n) => { forward[n.from] = n.to })
      ;(q.redirects || []).forEach((r) => { forward[r.from] = r.to })
      const byTitle = {}
      Object.values(q.pages || {}).forEach((p) => { byTitle[p.title] = p.thumbnail?.source || null })
      batch.forEach((t) => {
        let final = t
        for (let k = 0; k < 3 && forward[final]; k++) final = forward[final]
        cache[t] = byTitle[final] ?? null
      })
    } catch {
      batch.forEach((t) => { cache[t] = null }) // offline: gradients instead of photos
    }
  }
  try { sessionStorage.setItem(CACHE_KEY, JSON.stringify(cache)) } catch { /* ignore */ }
  return cache
}
