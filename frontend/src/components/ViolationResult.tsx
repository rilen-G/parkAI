import { AlertTriangle, CircleAlert, ScanSearch, ShieldCheck } from 'lucide-react'
import type { Result } from '../types/detection'

export function ViolationResult({ violations }: { violations: Result['violations'] }) {
  const findings = violations.findings ?? []
  const components = violations.components ?? []

  return <section className="result-section violation-results" aria-labelledby="violation-title">
    <div className="section-heading">
      <div>
        <h2 id="violation-title">Parking check</h2>
        <p>Three Philippine parking rules</p>
      </div>
      <span className={`status ${findings.length ? 'danger' : violations.available ? 'success' : 'neutral'}`}>
        {findings.length ? `${findings.length} to review` : violations.available ? 'No match' : 'Unavailable'}
      </span>
    </div>

    {!violations.available && <div className="model-message">
      <CircleAlert />
      <div><strong>Model not installed</strong><p>{violations.message}</p></div>
    </div>}

    {violations.available && findings.length === 0 && <div className="model-message clear">
      <ShieldCheck />
      <div><strong>No spatial rule was triggered</strong><p>{violations.message}</p></div>
    </div>}

    {findings.length > 0 && <div className="violation-list">
      {findings.map((finding, index) => <article className="violation-card" key={`${finding.violation_type}-${index}`}>
        <span className="violation-icon"><AlertTriangle /></span>
        <div>
          <div className="violation-card-head"><strong>{finding.label}</strong><span>{Math.round(finding.confidence * 100)}%</span></div>
          <p>{finding.reason}</p>
          <small><ScanSearch /> Evidence: vehicle + {finding.evidence.class_name.replaceAll('_', ' ')}</small>
        </div>
      </article>)}
    </div>}

    {violations.available && <p className="model-footnote">
      {components.length} component detection{components.length === 1 ? '' : 's'} · Draft evidence only; confirm the vehicle is actually parked.
    </p>}
  </section>
}
