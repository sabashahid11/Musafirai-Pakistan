import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="mx-auto max-w-md px-6 py-24 text-center">
      <p className="text-6xl">🧭</p>
      <h1 className="mt-4 text-2xl font-bold">Looks like you're off the map</h1>
      <p className="mt-2 text-sm text-muted">That page doesn't exist.</p>
      <Link to="/" className="btn btn-primary mt-6">Back home</Link>
    </div>
  )
}
