import type { ChangeEvent } from 'react'
import { BookOpenCheck, Camera, ImagePlus, ScanLine, X } from 'lucide-react'
import type { ParkingViolation } from '../types/detection'

interface Props {
  file: File | null
  preview: string | null
  processing: boolean
  violations: ParkingViolation[]
  selectedViolationCodes: string[]
  onFile: (file: File) => void
  onViolationChange: (code: string) => void
  onProcess: () => void
  onReset: () => void
  error: string | null
}

export function ImageUploader({ file, preview, processing, violations, selectedViolationCodes, onFile, onViolationChange, onProcess, onReset, error }: Props) {
  const selectFile = (event: ChangeEvent<HTMLInputElement>) => {
    const next = event.target.files?.[0]
    if (next) onFile(next)
    event.target.value = ''
  }

  return <section className="capture" aria-label="Vehicle photo and parking review">
    <div className={`dropzone ${preview ? 'has-image' : ''}`}>
      <input className="photo-input" type="file" accept="image/jpeg,image/png" aria-label={preview ? 'Change selected photo' : 'Take a photo or choose one from your library'} onChange={selectFile} />
      <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" /><span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
      {preview ? <img src={preview} alt="Selected vehicle and parking-scene preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera /></span><h2>Frame the parked vehicle</h2><p>Make the plate clear. You will record the observed parking rule yourself.</p><small>JPEG or PNG · up to 15 MB</small></div>}
      {preview && <span className="replace"><ImagePlus />Change photo</span>}
    </div>

    <section className={`violation-picker ${file ? '' : 'is-disabled'}`} aria-labelledby="violation-picker-title">
      <div className="violation-picker-heading"><BookOpenCheck /><div><h2 id="violation-picker-title">Record observed violations</h2><p>Select every rule that applies. These are reviewer entries, not AI findings.</p></div></div>
      <div className="violation-options">
        {violations.map(violation => <label className="violation-option" key={violation.code}>
          <input type="checkbox" disabled={!file || processing} checked={selectedViolationCodes.includes(violation.code)} onChange={() => onViolationChange(violation.code)} />
          <span><strong>{violation.label}</strong><small>{violation.legal_basis} · {violation.scope}</small></span>
        </label>)}
      </div>
      <p className="violation-disclaimer">Check the scene and applicable local ordinance before issuing any citation. <a href="https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html" target="_blank" rel="noreferrer">Read RA 4136, Sec. 46</a>.</p>
    </section>

    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions">
      <button className="primary" disabled={!file || processing} onClick={onProcess}>{processing ? <span className="spinner" /> : <ScanLine />} {processing ? 'Detecting the plate…' : 'Save plate review'}</button>
      {file && <button className="icon-button" disabled={processing} onClick={onReset} aria-label="Remove selected image"><X /></button>}
    </div>
  </section>
}
