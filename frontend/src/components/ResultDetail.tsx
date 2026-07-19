import { ArrowLeft, Image as ImageIcon, Info } from 'lucide-react'
import type { Result } from '../types/detection'
import { MetadataResult } from './MetadataResult'
import { PlateResult } from './PlateResult'
import { ViolationResult } from './ViolationResult'

export function ResultDetail({ result, title = 'Scan complete', onBack, onNewScan }: { result: Result; title?: string; onBack?: () => void; onNewScan?: () => void }) {
  return <section id="results" className="results" aria-labelledby="results-title">
    <div className="results-head">
      {onBack && <button className="round-button" onClick={onBack} aria-label="Back to history"><ArrowLeft /></button>}
      <div><p className="eyebrow">Saved to your history</p><h2 id="results-title">{title}</h2><span>{(result.processing.processing_time_ms / 1000).toFixed(1)} sec · {result.id.slice(0, 8)}</span></div>
    </div>
    {result.annotated_image_url && <figure className="result-image"><img src={result.annotated_image_url} alt="Processed vehicle with detection overlays" /><figcaption><ImageIcon /> Processed evidence</figcaption></figure>}
    {result.warnings.length > 0 && <details className="review-notes"><summary><Info /> Review {result.warnings.length} note{result.warnings.length === 1 ? '' : 's'}</summary><ul>{result.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul></details>}
    <PlateResult result={result} />
    <ViolationResult violations={result.violations} />
    <MetadataResult metadata={result.metadata} />
    {onNewScan && <button className="secondary new-capture" onClick={onNewScan}>Scan another image</button>}
  </section>
}
