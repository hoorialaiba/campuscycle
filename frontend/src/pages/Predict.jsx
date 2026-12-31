import { useState } from 'react'
import { api } from '../api.js'
import { BLUE, Card, Chart, ORANGE } from '../charts.jsx'

const DEFAULT = { date: '2012-09-12', hour: 17, weather: 1, temp: 24, humidity: 55, windspeed: 12, holiday: false }

function ScenarioForm({ title, value, onChange }) {
  const set = (name, v) => onChange({ ...value, [name]: v })
  const number = (label, name, min, max) => (
    <label>{label}<input type="number" required min={min} max={max} step="any" value={value[name]} onChange={(e) => set(name, e.target.value)} /></label>
  )
  return (
    <fieldset>
      <legend>{title}</legend>
      <label>Date<input type="date" required value={value.date} onChange={(e) => set('date', e.target.value)} /></label>
      <label>Hour<select value={value.hour} onChange={(e) => set('hour', Number(e.target.value))}>
        {Array.from({ length: 24 }, (_, h) => <option key={h} value={h}>{h}:00</option>)}
      </select></label>
      <label>Weather<select value={value.weather} onChange={(e) => set('weather', Number(e.target.value))}>
        <option value={1}>Clear / partly cloudy</option><option value={2}>Mist / cloudy</option>
        <option value={3}>Light rain / snow</option><option value={4}>Heavy rain / ice</option>
      </select></label>
      {number('Temperature °C', 'temp', -30, 55)}
      {number('Humidity %', 'humidity', 0, 100)}
      {number('Wind speed', 'windspeed', 0, 150)}
      <label className="check"><input type="checkbox" checked={value.holiday} onChange={(e) => set('holiday', e.target.checked)} />Public holiday</label>
    </fieldset>
  )
}

export default function Predict() {
  const [baseline, setBaseline] = useState(DEFAULT)
  const [scenario, setScenario] = useState({ ...DEFAULT, weather: 3, temp: 18, humidity: 85 })
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  async function run(e) {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      const [one, two, day] = await Promise.all([
        api('/api/predict', { body: baseline }),
        api('/api/predict', { body: scenario }),
        api('/api/simulate', { body: { baseline, scenario } }),
      ])
      setResult({ one, two, day, hours: [baseline.hour, scenario.hour] })
    } catch (err) { setError(err.message); setResult(null) }
    setBusy(false)
  }

  const change = result && result.day.scenario_total - result.day.baseline_total
  const tile = (label, p, hour) => (
    <div className="kpi">
      <span>{label}, {hour}:00</span><b>{Math.round(p.prediction)} rentals</b>
      <small>Typical for this hour: {Math.round(p.typical)}{p.actual != null && ` · actually recorded: ${p.actual}`}</small>
    </div>
  )
  return (
    <>
      <h1>Predict and simulate</h1>
      <p className="banner">Model estimate from 2011-2012 data. It is not a live operational forecast.</p>
      <form onSubmit={run}>
        <div className="grid">
          <ScenarioForm title="Scenario A (baseline)" value={baseline} onChange={setBaseline} />
          <ScenarioForm title="Scenario B (what if)" value={scenario} onChange={setScenario} />
        </div>
        <button disabled={busy}>{busy ? 'Estimating...' : 'Estimate demand'}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && (
        <>
          <div className="kpis">
            {tile('Scenario A', result.one, result.hours[0])}
            {tile('Scenario B', result.two, result.hours[1])}
            <div className="kpi"><span>Whole day, B compared with A</span>
              <b>{change > 0 ? '+' : ''}{change.toLocaleString()}</b>
              <small>A {result.day.baseline_total.toLocaleString()} · B {result.day.scenario_total.toLocaleString()}</small></div>
          </div>
          <Card title="Estimated demand through the day" note="Each scenario's weather is held constant for all 24 hours." wide>
            <Chart data={result.day.hours} x="hour" height={300} series={[{ key: 'baseline', name: 'Scenario A', color: BLUE }, { key: 'scenario', name: 'Scenario B', color: ORANGE }]} />
          </Card>
          <ul className="note">{result.day.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </>
      )}
    </>
  )
}
