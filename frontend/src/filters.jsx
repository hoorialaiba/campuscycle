import { createContext, useContext, useState } from 'react'
import { useApi } from './api.js'

const EMPTY = { start: '', end: '', season: '', weather: '', workingday: '' }
const Context = createContext(null)

export function FilterProvider({ children }) {
  const [filters, setFilters] = useState(EMPTY)
  return <Context.Provider value={{ filters, setFilters }}>{children}</Context.Provider>
}

export const useFilters = () => useContext(Context)

export function FilterBar() {
  const { filters, setFilters } = useFilters()
  const { data: meta } = useApi('/api/meta')
  const set = (name) => (e) => setFilters({ ...filters, [name]: e.target.value })
  const select = (label, name, options) => (
    <label>{label}
      <select value={filters[name]} onChange={set(name)}>
        <option value="">All</option>
        {options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
      </select>
    </label>
  )
  const date = (label, name) => (
    <label>{label}<input type="date" value={filters[name]} min={meta?.first_date} max={meta?.last_date} onChange={set(name)} /></label>
  )
  return (
    <div className="filters">
      {date('From', 'start')}
      {date('To', 'end')}
      {select('Season', 'season', [[1, 'Jan-Mar'], [2, 'Apr-Jun'], [3, 'Jul-Sep'], [4, 'Oct-Dec']])}
      {select('Weather', 'weather', [[1, 'Clear / partly cloudy'], [2, 'Mist / cloudy'], [3, 'Light rain / snow'], [4, 'Heavy rain / ice']])}
      {select('Day type', 'workingday', [[1, 'Working days'], [0, 'Non-working days']])}
      <button className="ghost" onClick={() => setFilters(EMPTY)}>Reset</button>
    </div>
  )
}
