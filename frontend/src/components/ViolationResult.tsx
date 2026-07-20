import { BookOpenCheck, CircleAlert, ExternalLink } from 'lucide-react'
import type { Result } from '../types/detection'

export function ViolationResult({ violations }: { violations: Result['violations'] }) {
  const selected = violations.selected || []
  return <section className="result-section violation-results" aria-labelledby="violation-title">
    <div className="section-heading"><div><h2 id="violation-title">Reviewer-recorded violations</h2><p>Grounded Philippine parking rules</p></div><span className={`status ${selected.length ? 'danger' : 'neutral'}`}>{selected.length ? `${selected.length} recorded` : 'None recorded'}</span></div>
    {selected.length === 0 ? <div className="model-message clear"><BookOpenCheck /><div><strong>No violation selected</strong><p>No parking violation was recorded for this review.</p></div></div> : <div className="violation-list">
      {selected.map(violation => <article className="violation-card" key={violation.code}><span className="violation-icon"><CircleAlert /></span><div><div className="violation-card-head"><strong>{violation.label}</strong><span>Recorded</span></div><p>{violation.description}</p><small>{violation.legal_basis} · {violation.scope}</small><a className="rule-source" href={violation.source_url} target="_blank" rel="noreferrer">{violation.source_name}<ExternalLink /></a></div></article>)}
    </div>}
    <p className="model-footnote">{violations.message}</p>
  </section>
}
