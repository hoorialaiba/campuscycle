import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export const BLUE = '#2a78d6'
export const ORANGE = '#eb6834'

export function Card({ title, note, children, wide }) {
  return (
    <section className={wide ? 'card wide' : 'card'}>
      <h2>{title}</h2>
      {note && <p className="note">{note}</p>}
      {children}
    </section>
  )
}

/** series: [{ key, name, color }] */
export function Chart({ type = 'line', data, x, series, height = 260, angle = false }) {
  const Root = type === 'bar' ? BarChart : LineChart
  return (
    <ResponsiveContainer width="100%" height={height}>
      <Root data={data} margin={{ top: 8, right: 12, bottom: angle ? 40 : 0, left: 0 }}>
        <CartesianGrid stroke="#e8e8e8" vertical={false} />
        <XAxis dataKey={x} tick={{ fontSize: 12 }} angle={angle ? -30 : 0} textAnchor={angle ? 'end' : 'middle'} interval={angle ? 0 : 'preserveStartEnd'} />
        <YAxis tick={{ fontSize: 12 }} width={48} />
        <Tooltip />
        {series.length > 1 && <Legend verticalAlign="top" />}
        {series.map((s) => type === 'bar'
          ? <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={[4, 4, 0, 0]} />
          : <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2} dot={false} />)}
      </Root>
    </ResponsiveContainer>
  )
}

export function Heatmap({ cells }) {
  const max = Math.max(...cells.map((c) => c.avg))
  const lookup = new Map(cells.map((c) => [`${c.weekday}-${c.hour}`, c.avg]))
  // one hue, light to dark
  const shade = (v) => `hsl(212 70% ${96 - (v / max) * 68}%)`
  return (
    <div className="scroll">
      <div className="heatmap">
        <span />
        {Array.from({ length: 24 }, (_, h) => <span key={h} className="axis">{h}</span>)}
        {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, d) => [
          <span key={day} className="axis">{day}</span>,
          ...Array.from({ length: 24 }, (_, h) => {
            const v = lookup.get(`${d}-${h}`)
            return <i key={`${d}-${h}`} style={{ background: v == null ? '#f1f1f1' : shade(v) }} title={`${day} ${h}:00, ${v == null ? 'no data' : `average ${v}`}`} />
          }),
        ])}
      </div>
      <p className="note">Lighter = fewer rentals. Darkest = {Math.round(max)} per hour. Hover a cell for its value.</p>
    </div>
  )
}
