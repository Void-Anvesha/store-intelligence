function KPICards({ metrics }) {
  const transactions = metrics?.transactions_count || 0
  const gmv = metrics?.revenue_gmv || 0
  const avgOrderValue = transactions > 0 ? gmv / transactions : 0
  const cards = [
    { label: 'Footfall', value: metrics?.unique_visitors || 0, helper: 'Unique visitors today' },
    { label: 'In Store Now', value: metrics?.live_occupancy || 0, helper: 'Live from Redis' },
    { label: 'Conversion Rate', value: `${Math.round((metrics?.conversion_rate || 0) * 100)}%`, helper: 'Visitors -> purchase' },
    { label: 'Total GMV', value: `Rs ${Math.round(gmv).toLocaleString('en-IN')}`, helper: 'Revenue today' },
    { label: 'Avg Order Value', value: `Rs ${Math.round(avgOrderValue).toLocaleString('en-IN')}`, helper: 'Average spend' },
    { label: 'Avg Dwell', value: `${Math.round(metrics?.avg_dwell_time_minutes || 0)} min`, helper: 'Time spent inside' },
  ]
  return (
    <div className="kpi-grid">
      {cards.map((card) => (
        <div key={card.label} className="kpi-card">
          <span>{card.label}</span>
          <strong>{card.value}</strong>
          <p>{card.helper}</p>
        </div>
      ))}
    </div>
  )
}

export default KPICards
