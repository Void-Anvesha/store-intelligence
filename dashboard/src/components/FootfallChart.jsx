function FootfallChart({ points }) {
  const rows = points.length > 0 ? points.map((point) => ({
    label: point.hour,
    value: point.visitors,
  })) : [{ label: 'No data', value: 0 }]
  const maxValue = Math.max(...rows.map((point) => point.value), 1)

  return (
    <div>
      <h2>Hourly Footfall Chart</h2>
      <div className="horizontal-chart">
        {rows.map((point) => (
          <div key={point.label} className="horizontal-row">
            <span>{point.label}</span>
            <div className="horizontal-bar">
              <div style={{ width: `${(point.value / maxValue) * 100}%` }} />
            </div>
            <strong>{point.value}</strong>
          </div>
        ))}
      </div>
    </div>
  )
}

export default FootfallChart
