import { useState, type ChangeEvent } from 'react'
import { BookOpenCheck, Camera, CheckCircle2, ImagePlus, ScanLine, X } from 'lucide-react'
import type { ParkingViolation } from '../types/detection'
import { ViolationGuideSheet } from './ViolationGuideSheet'

interface Props {
  file: File | null
  preview: string | null
  processing: boolean
  completed: boolean
  violations: ParkingViolation[]
  selectedViolationCodes: string[]
  onFile: (file: File) => void
  onViolationChange: (code: string) => void
  onProcess: () => void
  onReset: () => void
  error: string | null
}

export function ImageUploader({ file, preview, processing, completed, violations, selectedViolationCodes, onFile, onViolationChange, onProcess, onReset, error }: Props) {
  const [guideViolation, setGuideViolation] = useState<ParkingViolation | null>(null)

  const selectFile = (event: ChangeEvent<HTMLInputElement>) => {
    const next = event.target.files?.[0]
    if (next) onFile(next)
    event.target.value = ''
  }

  return <section className="capture" aria-label="Vehicle photo and parking review" aria-busy={processing}>
    <div className={`dropzone ${preview ? 'has-image' : ''}`}>
      <input className="photo-input" type="file" accept="image/jpeg,image/png" disabled={processing} aria-label={preview ? 'Change selected photo' : 'Take a photo or choose one from your library'} onChange={selectFile} />
      <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" /><span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
      {preview ? <img key={preview} src={preview} alt="Selected vehicle and parking-scene preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera /></span><h2>Frame the parked vehicle</h2><p>Make the plate clear. You will record the observed parking rule yourself.</p><small>JPEG or PNG · up to 15 MB</small></div>}
      {preview && <span className="replace"><ImagePlus />Change photo</span>}
    </div>

    {file && <section className="violation-picker" aria-labelledby="violation-picker-title">
      <div className="violation-picker-heading"><BookOpenCheck /><div><h2 id="violation-picker-title">Record observed violations</h2><p>Select every rule that applies.</p></div></div>
      <div className="violation-options">
        {violations.map(violation => <div className="violation-option" key={violation.code}>
          <label className="violation-choice">
            <input type="checkbox" disabled={processing || completed} checked={selectedViolationCodes.includes(violation.code)} onChange={() => onViolationChange(violation.code)} />
            <strong>{violation.label}</strong>
          </label>
          <button type="button" className="rule-example-button" disabled={processing} onClick={() => setGuideViolation(violation)} aria-label={`View example for ${violation.label}`}><span>View example</span></button>
        </div>)}
      </div>
      <p className="violation-disclaimer"><a href="https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html" target="_blank" rel="noreferrer">View parking rules (RA 4136, Secs. 46 and 52)</a></p>
      <ViolationGuideSheet violation={guideViolation} onDismiss={() => setGuideViolation(null)} />
    </section>}

    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions">
      <button type="button" className="primary" disabled={!file || processing || completed} onClick={onProcess}>{processing ? <span className="spinner" /> : completed ? <CheckCircle2 /> : <ScanLine />} {processing ? 'Detecting the plate…' : completed ? 'Scan complete' : 'Scan'}</button>
      {file && <button type="button" className="icon-button" disabled={processing} onClick={onReset} aria-label="Remove selected image"><X /></button>}
    </div>
  </section>
}
