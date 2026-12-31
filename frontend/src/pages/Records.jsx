import { useEffect, useState } from 'react'
import { useApi } from '../api.js'
import { FilterBar, useFilters } from '../filters.jsx'

const COLUMNS = [['datetime', 'Date and hour'], ['season', 'Season'], ['weather', 'Weather'], ['temp', 'Temp °C'],
  ['humidity', 'Humidity %'], ['windspeed', 'Wind'], ['holiday', 'Holiday'], ['workingday', 'Working'],
  ['casual', 'Casual'], ['registered', 'Registered'], ['count', 'Total']]

export default function Records() {
  const { filters } = useFilters()
  const [view, setView] = useState({ page: 1, sort: 'datetime', order: 'desc', search: '' })
  useEffect(() => setView((v) => ({ ...v, page: 1 })), [filters])
  const { data, error } = useApi('/api/records', { ...filters, ...view })
  const pages = data ? Math.max(1, Math.ceil(data.total / data.size)) : 1
  const sortBy = (col) => setView({ ...view, page: 1, sort: col, order: view.sort === col && view.order === 'desc' ? 'asc' : 'desc' })
  return (
    <>
      <h1>Hourly records</h1>
      <FilterBar />
      <label className="search">Search date or time
        <input value={view.search} maxLength={20} placeholder="e.g. 2012-07-04" onChange={(e) => setView({ ...view, page: 1, search: e.target.value })} />
      </label>
      {error && <p className="error">{error}</p>}
      {data && (
        <section className="card">
          <div className="scroll">
            <table>
              <thead><tr>{COLUMNS.map(([key, label]) => (
                <th key={key}><button onClick={() => sortBy(key)}>{label}{view.sort === key ? (view.order === 'asc' ? ' ▲' : ' ▼') : ''}</button></th>
              ))}</tr></thead>
              <tbody>{data.rows.map((r) => <tr key={r.datetime}>{COLUMNS.map(([key]) => <td key={key}>{r[key]}</td>)}</tr>)}</tbody>
            </table>
          </div>
          <div className="pager">
            <button disabled={view.page <= 1} onClick={() => setView({ ...view, page: view.page - 1 })}>Previous</button>
            <span>Page {view.page} of {pages} · {data.total.toLocaleString()} records</span>
            <button disabled={view.page >= pages} onClick={() => setView({ ...view, page: view.page + 1 })}>Next</button>
          </div>
        </section>
      )}
    </>
  )
}
