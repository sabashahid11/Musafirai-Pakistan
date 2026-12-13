export const pkr = (n) => (n == null ? '–' : `PKR ${Math.round(n).toLocaleString('en-PK')}`)
export const num = (n) => (n == null ? '–' : Math.round(n).toLocaleString('en-PK'))

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
export const currentMonth = () => MONTHS[new Date().getMonth()]
export const monthOf = (isoDate) => (isoDate ? MONTHS[new Date(isoDate).getMonth()] : null)

export function monthsText(months) {
  if (!months?.length) return 'Year-round'
  if (months.length === 12) return 'Year-round'
  // compress consecutive runs: Apr–Oct
  const idx = months.map((m) => MONTHS.indexOf(m)).sort((a, b) => a - b)
  const runs = []
  let start = idx[0], prev = idx[0]
  for (const i of idx.slice(1)) {
    if (i === prev + 1) { prev = i; continue }
    runs.push([start, prev]); start = prev = i
  }
  runs.push([start, prev])
  return runs.map(([a, b]) => (a === b ? MONTHS[a] : `${MONTHS[a]}–${MONTHS[b]}`)).join(', ')
}

export const shortName = (name) => name.split(/[:(]/)[0].trim()

export const ENV_GRADIENTS = {
  Mountains: 'from-[#2F6690] to-[#1f5f3f]',
  Lakes: 'from-[#3A9BDC] to-[#2F6690]',
  Beaches: 'from-[#F2A541] to-[#3A9BDC]',
  Forests: 'from-[#2E8B57] to-[#184a31]',
  Historical: 'from-[#9B5DE5] to-[#5b3a8a]',
  Desert: 'from-[#E0A458] to-[#C1440E]',
  Cultural: 'from-[#D81E5B] to-[#8a1d4a]',
}

export const stayText = (a, b) => (a === b ? `${a} day${a === 1 ? '' : 's'}` : `${a}–${b} days`)
