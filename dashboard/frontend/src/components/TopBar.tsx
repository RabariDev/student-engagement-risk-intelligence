import type { Summary } from '../api/types'

export function TopBar({ summary }: { summary: Summary }) {
  return (
    <div className="topbar">
      <div className="topbar-inner">
        <div className="brand">
          <span className="brand-mark" />
          <span className="brand-name">Student Risk Intelligence</span>
          <span className="brand-sub">Model Dashboard</span>
        </div>
        <div className="topbar-meta">
          <span className="champion-chip">
            ★ Champion: {summary.champion_display_name} · v{summary.registered_model_version}
          </span>
          <span>{summary.scored_population} students scored</span>
        </div>
      </div>
    </div>
  )
}
