import { useApi } from '../api.js'
import { BLUE, Card, Chart, ORANGE } from '../charts.jsx'

export default function Model() {
  const { data, error } = useApi('/api/model')
  if (error) return <p className="error">{error}</p>
  if (!data) return <p>Loading...</p>
  const { split, variants, selected } = data
  return (
    <>
      <h1>Model performance</h1>
      <p>Chronological split: trained up to {split.train_end.slice(0, 10)}, tested on {split.test_start.slice(0, 10)} to {split.test_end.slice(0, 10)} ({split.test_rows.toLocaleString()} hours). The variant used for predictions is chosen on January to June 2012, not on the test months.</p>
      <section className="card">
        <div className="scroll">
          <table>
            <thead><tr><th>Model</th><th>Validation RMSE</th><th>Test MAE</th><th>Test RMSE</th><th>Test R²</th><th>Test RMSLE</th></tr></thead>
            <tbody>{Object.entries(variants).map(([key, v]) => (
              <tr key={key} className={key === selected ? 'selected' : ''}>
                <td>{v.label}{key === selected && ' (used for predictions)'}</td>
                <td>{v.validation.rmse.toFixed(1)}</td><td>{v.test.mae.toFixed(1)}</td><td>{v.test.rmse.toFixed(1)}</td>
                <td>{v.test.r2.toFixed(3)}</td><td>{v.test.rmsle.toFixed(3)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </section>
      <div className="grid">
        <Card title="Actual and predicted daily rentals" note="Test period; only days 1-19 of each month exist." wide>
          <Chart data={data.daily} x="date" height={300} series={[{ key: 'actual', name: 'Actual', color: BLUE }, { key: 'predicted', name: 'Predicted', color: ORANGE }]} />
        </Card>
        <Card title="Average by hour" note="Where the curves separate, the linear model underfits." wide>
          <Chart data={data.error_by_hour} x="hour" series={[{ key: 'actual', name: 'Actual', color: BLUE }, { key: 'predicted', name: 'Predicted', color: ORANGE }]} />
        </Card>
        <Card title="Mean error by hour" note="Predicted minus actual. Below zero means under-prediction." wide>
          <Chart type="bar" data={data.error_by_hour} x="hour" series={[{ key: 'bias', name: 'Mean error', color: BLUE }]} />
        </Card>
      </div>
    </>
  )
}
