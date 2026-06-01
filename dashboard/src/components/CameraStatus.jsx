function CameraStatus({ activeCount }) {
  return (
    <div>
      <h2>Camera Status</h2>
      <div className="status-grid">
        <div className="status-item">
          <span className="camera-dot" />
          <strong>{activeCount}</strong>
          <span>Active cameras</span>
          <span>Reported by API</span>
          <small>camera_status</small>
        </div>
      </div>
    </div>
  )
}

export default CameraStatus
