import { BookOpenCheck, CircleAlert } from 'lucide-react'
import type { Result } from '../types/detection'

export function ViolationResult({ violations }: { violations: Result['violations'] }) {
  const selected = violations.selected || []
  return <section className="result-section violation-results" aria-labelledby="violation-title">
    <div className="section-heading"><h2 id="violation-title">Recorded violations</h2><span className={`section-status ${selected.length ? 'danger' : 'neutral'}`}>{selected.length ? `${selected.length} recorded` : 'None recorded'}</span></div>
    {selected.length === 0 ? <div className="model-message clear"><BookOpenCheck /><div><strong>No violation selected</strong><p>No parking violation was recorded for this review.</p></div></div> : <div className="violation-list">
      {selected.map(violation => <article className="violation-card" key={violation.code}><span className="violation-icon"><CircleAlert /></span><div><div className="violation-card-head"><strong>{violation.label}</strong></div><p>{violation.description}</p><small>{violation.legal_basis} · {violation.scope}</small></div></article>)}
    </div>}
  </section>
}
