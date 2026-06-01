import { useEffect, useState } from 'react'
import KPICards from './components/KPICards'
import ConversionFunnel from './components/ConversionFunnel'
import FootfallChart from './components/FootfallChart'
import AnomalyFeed from './components/AnomalyFeed'
import ZoneChart from './components/ZoneChart'
import CameraStatus from './components/CameraStatus'
import { loadDashboardData } from './api'

function App() {
  const [lastUpdated, setLastUpdated] = useState(new Date())
  const [data, setData] = useState({ metrics: null, funnel: null, anomalies: [], zones: [], sales: null })
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function refresh() {
      try {
        const nextData = await loadDashboardData()
        if (active) {
          setData(nextData)
          setLastUpdated(new Date())
          setError('')
        }
      } catch (err) {
        if (active) {
          setError('Live API unavailable')
          setLastUpdated(new Date())
        }
      }
    }

    refresh()
    const intervalId = window.setInterval(() => {
      refresh()
    }, 10000)

    return () => {
      active = false
      window.clearInterval(intervalId)
    }
  }, [])

  return (
    <div className="dashboard-shell">
      <header className="dashboard-header">
        <div className="dashboard-title">
          <span className="live-dot" />
          <h1>Store Intelligence - <span>Brigade Road, Bangalore</span></h1>
        </div>
        <div className="header-actions">
          {error && <p className="status-warning">{error}</p>}
          <p>Last updated: {lastUpdated.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', second: '2-digit' })}</p>
        </div>
      </header>
      <main className="dashboard-content">
        <KPICards metrics={data.metrics} />
        <section className="dashboard-grid">
          <div className="panel fullwidth funnel-panel">
            <ConversionFunnel funnel={data.funnel?.funnel || []} />
          </div>
          <div className="panel">
            <FootfallChart points={data.sales?.hourly_data || []} />
          </div>
          <div className="panel">
            <AnomalyFeed anomalies={data.anomalies || []} />
          </div>
          <div className="panel">
            <ZoneChart zones={data.zones || []} />
          </div>
          <div className="panel">
            <CameraStatus activeCount={data.metrics?.cameras_active || 0} />
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
