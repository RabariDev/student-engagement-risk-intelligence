import type { Summary } from '../api/types'

export function Footer({ summary }: { summary: Summary }) {
  return (
    <footer>
      <div className="footer-grid">
        <div>
          <div className="footer-title">About this run</div>
          <p>
            Every figure above is read live from the local pipeline's own outputs (deltalake + pandas/sklearn/xgboost
            + MLflow) against the UCI "Predict Students' Dropout and Academic Success" dataset —{' '}
            {summary.total_students.toLocaleString()} students, {(summary.overall_dropout_rate * 100).toFixed(1)}%
            overall dropout rate. Re-run <code className="mono">python run_pipeline.py</code> at the repo root and
            reload this page to see new numbers. A native PySpark + Unity Catalog mirror of the same logic ships in{' '}
            <code className="mono">databricks_notebooks/</code>. Registered model:{' '}
            <code className="mono">{summary.registered_model_name}</code>, version{' '}
            {summary.registered_model_version}, alias <code className="mono">champion</code>.
          </p>
        </div>
        <div>
          <div className="footer-title">Stack</div>
          <p>FastAPI backend reading Delta/Parquet/joblib artifacts directly, React (Vite) frontend, no database.</p>
        </div>
      </div>
    </footer>
  )
}
