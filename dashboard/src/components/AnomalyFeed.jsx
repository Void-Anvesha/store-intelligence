function AnomalyFeed({ anomalies }) {
  const items = anomalies.length > 0 ? anomalies : []

  return (
    <div>
      <h2>Anomalies Feed</h2>
      <div className="feed-list">
        {items.length === 0 && <p className="empty-state">No anomalies detected</p>}
        {items.map((item) => (
          <div key={item.alert_id} className="feed-item">
            <span className={`severity-dot ${item.severity}`} />
            <strong>{item.severity.toUpperCase()}</strong>
            <p>{item.description}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

export default AnomalyFeed
