import { ScanLine } from 'lucide-react'

export function ProcessingIndicator() {
  return <div className="processing" role="status" aria-live="polite">
    <div className="processing-mark" aria-hidden="true"><ScanLine /><span /></div>
    <div><strong>Detecting and reading the plate…</strong><p>Running OCR and saving your reviewer-recorded parking choices.</p></div>
  </div>
}
