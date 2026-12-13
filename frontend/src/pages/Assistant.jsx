import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import { ArrowUp, Info, RotateCcw, MessageCircle, Wrench } from 'lucide-react'
import { MiniCard } from '../components/DestinationCard'
import { api } from '../lib/api'
import { useAppData } from '../lib/hooks'

const STORE = 'musafir-chat-v1'
const STARTERS = [
  'Where should I go in December with my family? We like snow.',
  'Plan a 4-day Hunza trip for 3 friends on a student budget',
  "What's the weather like in Skardu this week?",
  'Compare Neelum Valley and Kumrat Valley for a July trip',
  'Somewhere like Fairy Meadows but less crowded?',
  'Cheapest beach trip from Karachi for 2 days',
]
const TOOL_LABELS = {
  search_destinations: 'Searched destinations',
  recommend_destinations: 'Ran recommender',
  get_destination_details: 'Read destination facts',
  estimate_trip_budget: 'Estimated budget',
  get_weather_forecast: 'Checked live weather',
  find_similar_destinations: 'Found similar places',
}

export default function Assistant() {
  const { meta } = useAppData()
  const [params, setParams] = useSearchParams()
  const [messages, setMessages] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem(STORE) || '[]') } catch { return [] }
  })
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const endRef = useRef(null)
  const sentInitial = useRef(false)

  useEffect(() => { try { sessionStorage.setItem(STORE, JSON.stringify(messages)) } catch { /* ignore */ } }, [messages])
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages, busy])

  const send = async (text) => {
    const t = (text ?? input).trim()
    if (!t || busy) return
    const next = [...messages, { role: 'user', text: t }]
    setMessages(next); setInput(''); setBusy(true)
    try {
      const res = await api.chat(next.map(({ role, text }) => ({ role, text })))
      setMessages((m) => [...m, { role: 'assistant', text: res.reply, destinations: res.destinations, tools: res.tools_used, source: res.source }])
    } catch (err) {
      setMessages((m) => [...m, { role: 'assistant', text: `Sorry, something went wrong: ${err.message}`, error: true }])
    } finally { setBusy(false) }
  }

  // auto-send ?q= from other pages (once)
  useEffect(() => {
    const q = params.get('q')
    if (q && !sentInitial.current) {
      sentInitial.current = true
      setParams({}, { replace: true })
      send(q)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="mx-auto flex h-[calc(100dvh-4rem-4.5rem)] max-w-3xl flex-col px-4 lg:h-[calc(100dvh-4rem)]">
      <div className="flex items-center gap-3 border-b border-sand-200 py-4">
        <span className="grid h-11 w-11 place-items-center rounded-2xl bg-forest-700 text-white"><MessageCircle className="h-5 w-5" /></span>
        <div className="flex-1">
          <h1 className="font-bold">MusafirAI travel agent</h1>
          <p className="text-xs text-muted">{meta.ai_enabled ? 'Powered by Gemini · answers from our destination data, live weather and budget model' : 'Offline mode: add a Gemini API key for full AI chat'}</p>
        </div>
        {messages.length > 0 && (
          <button onClick={() => setMessages([])} className="btn btn-ghost !px-3 !py-2 text-xs" title="New chat"><RotateCcw className="h-3.5 w-3.5" /> New</button>
        )}
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto py-6">
        {!meta.ai_enabled && (
          <div className="flex gap-2 rounded-2xl bg-amber-50 p-3 text-xs text-amber-900"><Info className="h-4 w-4 shrink-0" />
            No GEMINI_API_KEY is set on the server, so replies come from the keyword recommender. See the README to add a free key.</div>
        )}
        {messages.length === 0 && (
          <div className="pt-6 text-center">
            <p className="text-2xl font-extrabold tracking-tight">Assalam-o-Alaikum! Where to?</p>
            <p className="mt-1 text-sm text-muted">Ask anything about planning a trip in Pakistan.</p>
            <div className="mt-6 grid gap-2 sm:grid-cols-2">
              {STARTERS.map((s) => (
                <button key={s} onClick={() => send(s)} className="card p-3 text-left text-sm transition hover:border-forest-300">{s}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'} rise`}>
            {m.role === 'user' ? (
              <div className="max-w-[85%] rounded-3xl rounded-br-lg bg-forest-700 px-4 py-2.5 text-sm text-white">{m.text}</div>
            ) : (
              <div className="w-full max-w-[95%] space-y-3">
                <div className={`prose-chat rounded-3xl rounded-bl-lg border px-4 py-3 text-sm leading-relaxed ${m.error ? 'border-amber-200 bg-amber-50' : 'border-sand-200 bg-white'}`}>
                  <ReactMarkdown>{m.text}</ReactMarkdown>
                </div>
                {m.tools?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pl-1">
                    {[...new Set(m.tools)].map((t) => (
                      <span key={t} className="inline-flex items-center gap-1 rounded-full bg-sand-100 px-2 py-0.5 text-[10px] font-medium text-muted"><Wrench className="h-2.5 w-2.5" /> {TOOL_LABELS[t] || t}</span>
                    ))}
                  </div>
                )}
                {m.destinations?.length > 0 && (
                  <div className="no-scrollbar -mx-4 flex gap-3 overflow-x-auto px-4 pb-1">{m.destinations.map((d) => <MiniCard key={d.id} d={d} />)}</div>
                )}
              </div>
            )}
          </div>
        ))}
        {busy && (
          <div className="flex items-center gap-2 text-sm text-muted">
            <span className="flex gap-1">{[0, 1, 2].map((i) => <span key={i} className="h-2 w-2 animate-bounce rounded-full bg-forest-400" style={{ animationDelay: `${i * 120}ms` }} />)}</span>
            Thinking and checking the data…
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={(e) => { e.preventDefault(); send() }} className="pb-4">
        <div className="flex items-end gap-2 rounded-3xl border border-sand-200 bg-white p-2 shadow-sm focus-within:border-forest-400 focus-within:ring-4 focus-within:ring-forest-100">
          <textarea rows={1} value={input} onChange={(e) => setInput(e.target.value)} maxLength={2000}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
            placeholder="e.g. 5 days in the north in May, 2 people, 60k each" className="max-h-32 flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none" />
          <button disabled={busy || !input.trim()} aria-label="Send" className="grid h-10 w-10 place-items-center rounded-2xl bg-forest-700 text-white disabled:opacity-40"><ArrowUp className="h-4 w-4" /></button>
        </div>
        <p className="mt-1.5 text-center text-[10px] text-muted">AI can make mistakes. Prices are estimates; check local conditions before travelling.</p>
      </form>
    </div>
  )
}
