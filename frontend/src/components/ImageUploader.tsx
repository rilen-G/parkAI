import { Camera, ImagePlus, ScanLine, X } from 'lucide-react'

interface Props { file: File | null; preview: string | null; processing: boolean; onFile: (file: File) => void; onProcess: () => void; onReset: () => void; error: string | null }

export function ImageUploader({ file, preview, processing, onFile, onProcess, onReset, error }: Props) {
  return <section className="capture" aria-label="Vehicle photo">
    <label className={`dropzone ${preview ? 'has-image' : ''}`}>
      <input type="file" accept="image/jpeg,image/png" capture="environment" aria-label="Take or choose a vehicle photo" onChange={event => { const next = event.target.files?.[0]; if (next) onFile(next) }} />
      <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" /><span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
      {preview ? <img src={preview} alt="Selected vehicle preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera /></span><h2>Aim at the plate</h2><p>Take a photo or choose one from your library.</p><small>JPEG or PNG · up to 15 MB</small></div>}
      {preview && <span className="replace"><ImagePlus />Change photo</span>}
    </label>
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions">
      <button className="primary" disabled={!file || processing} onClick={onProcess}>{processing ? <span className="spinner" /> : <ScanLine />} {processing ? 'Reading the plate…' : 'Scan this photo'}</button>
      {file && <button className="icon-button" disabled={processing} onClick={onReset} aria-label="Remove selected image"><X /></button>}
    </div>
  </section>
}
