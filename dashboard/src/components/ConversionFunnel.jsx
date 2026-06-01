function ConversionFunnel({ funnel }) {
  const steps = funnel.length > 0 ? funnel : [
    { stage: 'Entered Store', count: 0, pct: 0 },
    { stage: 'Browsed > 5 min', count: 0, pct: 0 },
    { stage: 'Reached Checkout Zone', count: 0, pct: 0 },
    { stage: 'Completed Purchase', count: 0, pct: 0 },
  ]
  const base = Math.max(steps[0]?.count || 0, 1)

  return (
    <div>
      <h2>Conversion Funnel</h2>
      <div className="funnel-list">
        {steps.map((step) => (
          <div key={step.stage} className="funnel-step">
            <span className="funnel-name">{step.stage}</span>
            <div className="funnel-bar">
              <div className="funnel-fill" style={{ width: `${Math.min((step.count / base) * 100, 100)}%` }} />
            </div>
            <div className="funnel-meta">
              <strong>{step.count}</strong>
              <small>{Math.round(step.pct)}%</small>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default ConversionFunnel
