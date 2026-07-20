import { ScanLine } from 'lucide-react'
import type { Result } from '../types/detection'

const Confidence = ({ label, value }: { label: string; value: number | null }) => <div className="confidence"><span>{label}</span><strong>{value == null ? 'Not available' : `${Math.round(value * 100)}%`}</strong>{value != null && <div className="meter"><span style={{ width: `${value * 100}%` }} /></div>}</div>

export function PlateResult({ result }: { result: Result }) {
  const confirmed = result.plate.is_valid && !result.plate.is_ambiguous && result.plate.clean_text
  return <section className="result-section"><div className="section-heading"><h2>Plate result</h2><span className={`status ${confirmed ? 'success' : 'neutral'}`}>{confirmed ? 'Plate confirmed' : result.plate.found ? 'Plate unverified' : 'No plate'}</span></div>
    {result.plate.found ? <><div className="plate-value"><ScanLine /><div><span>Recognized plate number</span><strong>{confirmed || result.plate.raw_text || 'Unreadable'}</strong>{result.plate.raw_text && confirmed && result.plate.raw_text !== confirmed && <small>Raw OCR: {result.plate.raw_text}</small>}{result.plate.was_corrected && <small>{result.plate.correction_count} position-aware OCR correction{result.plate.correction_count === 1 ? '' : 's'} applied</small>}{!confirmed && <small>OCR text was not confirmed as a supported Philippine plate format.</small>}</div></div><div className="confidence-grid"><Confidence label="Detection confidence" value={result.plate.detection_confidence} /><Confidence label="OCR confidence" value={result.plate.ocr_confidence} /></div>{result.plate.crop_url && <figure className="crop"><img src={result.plate.crop_url} alt="Detected license plate crop" /><figcaption>Largest detected plate region used for OCR</figcaption></figure>}</> : <div className="empty-detail"><ScanLine /><div><strong>No plate detected</strong><p>Try a closer, sharper photo with the full plate visible.</p></div></div>}
  </section>
}
