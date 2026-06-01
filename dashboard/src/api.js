const API_ROOT = import.meta.env.VITE_API_ROOT || 'http://localhost:8001/api/v1'

async function request(path) {
  const response = await fetch(`${API_ROOT}${path}`)
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }
  return response.json()
}

export async function loadDashboardData() {
  const [metrics, funnel, anomalies, zones, sales] = await Promise.all([
    request('/metrics'),
    request('/funnel'),
    request('/anomalies?limit=5'),
    request('/zones'),
    request('/sales-correlation'),
  ])

  return { metrics, funnel, anomalies, zones, sales }
}
