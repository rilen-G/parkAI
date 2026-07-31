import { CarFront, ScanLine } from 'lucide-react'
import type { Result } from '../types/detection'

const confidencePercentage = (value: number) => Math.round(value * 100)
const confidenceLevel = (value: number) => {
  const percentage = confidencePercentage(value)
  return percentage >= 80 ? 'high' : percentage >= 40 ? 'medium' : 'low'
}

const Confidence = ({ label, value }: { label: string; value: number | null }) => <div className="confidence"><span>{label}</span><strong>{value == null ? 'Not available' : `${confidencePercentage(value)}%`}</strong>{value != null && <div className={`meter ${confidenceLevel(value)}`}><span style={{ width: `${value * 100}%` }} /></div>}</div>

export function PlateResult({ result }: { result: Result }) {
  const confirmed = result.plate.is_valid && !result.plate.is_ambiguous && result.plate.clean_text
  const state = result.plate.detection_state || (confirmed ? 'confirmed' : result.plate.found ? 'possible' : 'none')
  const noSupportedVehicle = state === 'none' && result.vehicle?.status === 'not_detected'
  return <section className="result-section"><div className="section-heading"><h2>Plate result</h2><span className={`section-status ${state === 'confirmed' ? 'success' : state === 'possible' ? 'warning' : 'neutral'}`}>{state === 'confirmed' ? 'Plate confirmed' : state === 'possible' ? 'Possible plate region' : noSupportedVehicle ? 'No vehicle' : 'No plate'}</span></div>
    {state !== 'none' ? <><div className={`plate-value ${state === 'possible' ? 'possible' : ''}`}><ScanLine /><div><span>{state === 'confirmed' ? 'Recognized plate number' : 'Unverified detector match'}</span><strong>{confirmed || result.plate.raw_text || 'Unreadable'}</strong>{result.plate.raw_text && confirmed && result.plate.raw_text !== confirmed && <small>Raw OCR: {result.plate.raw_text}</small>}{result.plate.was_corrected && <small>{result.plate.correction_count} position-aware OCR correction{result.plate.correction_count === 1 ? '' : 's'} applied</small>}{!confirmed && <small>The detector found a plate-like region, but OCR could not verify a supported Philippine plate.</small>}</div></div><div className="confidence-grid"><Confidence label="Detector match" value={result.plate.detection_confidence} /><Confidence label="OCR confidence" value={result.plate.ocr_confidence} /></div>{result.plate.crop_url && <figure className="crop"><img src={result.plate.crop_url} alt="Possible license plate crop" loading="lazy" decoding="async" /></figure>}</> : <div className="empty-detail">{noSupportedVehicle ? <CarFront /> : <ScanLine />}<div><strong>{noSupportedVehicle ? 'No supported vehicle detected' : 'No plate detected'}</strong><p>{noSupportedVehicle ? 'Choose a photo containing a clearly visible car, motorcycle, bus, or truck.' : 'A vehicle may be present, but its plate was not found. Try a closer, sharper photo with the full plate visible.'}</p></div></div>}
  </section>
}
