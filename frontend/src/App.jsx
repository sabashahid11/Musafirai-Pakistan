import { useEffect, useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { Spinner } from './components/ui'
import { api } from './lib/api'
import { AppData } from './lib/hooks'
import { fetchWikiImages } from './lib/wiki'
import Home from './pages/Home'
import Explore from './pages/Explore'
import Destination from './pages/Destination'
import Plan from './pages/Plan'
import Itinerary from './pages/Itinerary'
import Budget from './pages/Budget'
import Weather from './pages/Weather'
import MapPage from './pages/MapPage'
import Compare from './pages/Compare'
import Insights from './pages/Insights'
import Assistant from './pages/Assistant'
import NotFound from './pages/NotFound'

export const HERO_TITLE = 'Passu Cones'

export default function App() {
  const [data, setData] = useState({ meta: null, all: [], images: {} })
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([api.meta(), api.destinations({ sort: 'popular' })])
      .then(([meta, res]) => {
        setData({ meta, all: res.results, images: {} })
        // photos load in the background; gradients show until they arrive
        fetchWikiImages([HERO_TITLE, ...res.results.map((d) => d.wiki_title)])
          .then((images) => setData((d) => ({ ...d, images })))
      })
      .catch(setError)
  }, [])

  if (error) {
    return (
      <div className="mx-auto max-w-md p-10 text-center">
        <h1 className="text-xl font-bold">Can't reach the MusafirAI server</h1>
        <p className="mt-2 text-sm text-muted">Start the backend with <code className="rounded bg-sand-100 px-1">uvicorn api.main:app --reload</code> and refresh. ({error.message})</p>
      </div>
    )
  }
  if (!data.meta) return <Spinner label="Loading MusafirAI…" />

  return (
    <AppData.Provider value={data}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="explore" element={<Explore />} />
            <Route path="destinations/:id" element={<Destination />} />
            <Route path="plan" element={<Plan />} />
            <Route path="itinerary" element={<Itinerary />} />
            <Route path="budget" element={<Budget />} />
            <Route path="weather" element={<Weather />} />
            <Route path="map" element={<MapPage />} />
            <Route path="compare" element={<Compare />} />
            <Route path="insights" element={<Insights />} />
            <Route path="assistant" element={<Assistant />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AppData.Provider>
  )
}
