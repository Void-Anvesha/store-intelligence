function ZoneChart({ zones }) {
  const rows = zones.length > 0 ? zones.map((zone) => ({
    name: zone.zone,
    visitors: zone.traffic_count,
    dwell: Math.round((zone.avg_dwell_sec || 0) / 60),
  })) : [{ name: 'No zone data', visitors: 0, dwell: 0 }]
  const maxVisitors = Math.max(...rows.map((zone) => zone.visitors), 1)

  return (
    <div>
      <h2>Zone Traffic</h2>
      <div className="zone-list">
        {rows.map((zone) => (
          <div key={zone.name} className="zone-item">
            <div className="zone-row">
              <span>{zone.name}</span>
              <div className="zone-bar">
                <div className="zone-fill" style={{ width: `${(zone.visitors / maxVisitors) * 100}%` }} />
              </div>
              <strong>{zone.visitors} visits</strong>
              <small>avg {zone.dwell} min</small>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default ZoneChart
