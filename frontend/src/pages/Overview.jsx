import { useApi } from '../api.js'
import { FilterBar, useFilters } from '../filters.jsx'
import { BLUE, Card, Chart, Heatmap, ORANGE } from '../charts.jsx'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const avg = (key = 'avg') => [{ key, name: 'Average rentals per hour', color: BLUE }]

function Kpi({ label, value, detail }) {
  return <div className="kpi"><span>{label}</span><b>{value}</b><small>{detail}</small></div>
}

export default function Overview() {
  const { filters } = useFilters()
  const { data, error } = useApi('/api/summary', filters)
  const k = data?.kpis
  return (
    <>
      <h1>Demand overview</h1>
      <FilterBar />
      {error && <p className="error">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data?.empty && <p>No records match these filters.</p>}
      {k && (
        <>
          <div className="kpis">
            <Kpi label="Total rentals" value={k.total_rentals.toLocaleString()} detail={`${k.rows.toLocaleString()} hourly records`} />
            <Kpi label="Average per hour" value={k.avg_per_hour} detail={`${k.avg_per_day.toLocaleString()} per recorded day`} />
            <Kpi label="Peak hour" value={`${k.peak_hour}:00`} detail={`average ${k.peak_hour_avg}`} />
            <Kpi label="Busiest day" value={k.peak_day} detail={`${k.peak_day_total.toLocaleString()} rentals`} />
            <Kpi label="Date coverage" value={`${k.days} days`} detail={`${k.first_date} to ${k.last_date}`} />
          </div>
          <div className="grid">
            <Card title="Demand by hour" note="Average rentals per hour" wide>
              <Chart data={data.hourly} x="hour" series={[{ key: 'working', name: 'Working days', color: BLUE }, { key: 'nonworking', name: 'Non-working days', color: ORANGE }]} />
            </Card>
            <Card title="Monthly trend" note="Average rentals per hour">
              <Chart data={data.monthly.map((m) => ({ ...m, name: MONTHS[m.month - 1] }))} x="name" series={[{ key: 'y2011', name: '2011', color: BLUE }, { key: 'y2012', name: '2012', color: ORANGE }]} />
            </Card>
            <Card title="Working day, weekend, holiday" note="Average rentals per hour">
              <Chart type="bar" data={data.day_group} x="group" series={avg()} />
            </Card>
            <Card title="Day of week" note="Average rentals per hour">
              <Chart type="bar" data={data.weekday} x="day" series={avg()} />
            </Card>
            <Card title="Season" note="Average rentals per hour">
              <Chart type="bar" data={data.season} x="season" series={avg()} />
            </Card>
            <Card title="Weather impact" note={data.weather.map((w) => `${w.weather}: ${w.n} h`).join(' · ')}>
              <Chart type="bar" data={data.weather.map((w) => ({ ...w, weather: w.weather.split(' /')[0] }))} x="weather" series={avg()} />
            </Card>
            <Card title="Temperature (°C)" note="Average rentals per hour">
              <Chart type="bar" data={data.temperature} x="bin" series={avg()} angle />
            </Card>
            <Card title="Humidity (%)" note="Average rentals per hour" wide>
              <Chart type="bar" data={data.humidity} x="bin" series={avg()} />
            </Card>
            <Card title="Demand by day and hour" wide>
              <Heatmap cells={data.heatmap} />
            </Card>
          </div>
        </>
      )}
    </>
  )
}
