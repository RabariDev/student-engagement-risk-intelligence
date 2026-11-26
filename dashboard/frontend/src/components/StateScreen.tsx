interface Props {
  kind: 'loading' | 'error'
  message?: string
  onRetry?: () => void
}

export function StateScreen({ kind, message, onRetry }: Props) {
  if (kind === 'loading') {
    return (
      <div className="state-screen">
        <div className="spinner" />
        <div className="state-title">Loading Student Risk Intelligence…</div>
        <div className="state-desc">Pulling live numbers from the pipeline outputs and running SHAP.</div>
      </div>
    )
  }

  return (
    <div className="state-screen">
      <div className="state-title">Couldn't reach the API</div>
      <div className="state-desc">
        {message ?? 'The backend did not respond.'} Make sure it's running:
        <br />
        <code>uvicorn dashboard.backend.main:app --reload --port 8000</code> (from the repo root)
      </div>
      {onRetry && (
        <button className="retry-btn" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  )
}
