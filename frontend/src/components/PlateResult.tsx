import { ScanLine } from 'lucide-react'
import type { Result } from '../types/detection'

const Confidence = ({ label, value }: { label: string; value: number | null }) => <div className="confidence"><span>{label}</span><strong>{value == null ? 'Not available' : `${Math.round(value * 100)}%`}</strong>{value != null && <div className="meter"><span style={{ width: `${value * 100}%` }} /></div>}</div>

export function PlateResult({ result }: { result: Result }) {
  return <section className="result-section"><div className="section-heading"><h2>Plate result</h2><span className={`status ${result.plate.found ? 'success' : 'neutral'}`}>{result.plate.found ? 'Plate detected' : 'No plate'}</span></div>
    {result.plate.found ? <><div className="plate-value"><ScanLine /><div><span>Recognized plate</span><strong>{result.plate.clean_text || 'OCR unavailable'}</strong>{result.plate.raw_text && <small>Raw: {result.plate.raw_text}</small>}</div></div><div className="confidence-grid"><Confidence label="Detection confidence" value={result.plate.detection_confidence} /><Confidence label="OCR confidence" value={result.plate.ocr_confidence} /></div>{result.plate.crop_url && <figure className="crop"><img src={result.plate.crop_url} alt="Detected license plate crop" /><figcaption>Primary plate crop</figcaption></figure>}</> : <div className="empty-detail"><ScanLine /><div><strong>No plate detected</strong><p>Try a closer, sharper photo with the full plate visible.</p></div></div>}
  </section>
}
