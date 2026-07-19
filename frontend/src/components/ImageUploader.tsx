import type { ChangeEvent } from 'react'
import { Camera, ImagePlus, ScanLine, X } from 'lucide-react'

interface Props { file: File | null; preview: string | null; processing: boolean; onFile: (file: File) => void; onProcess: () => void; onReset: () => void; error: string | null }

export function ImageUploader({ file, preview, processing, onFile, onProcess, onReset, error }: Props) {
  const selectFile = (event: ChangeEvent<HTMLInputElement>) => {
    const next = event.target.files?.[0]
    if (next) onFile(next)
    event.target.value = ''
  }

  return <section className="capture" aria-label="Vehicle photo">
    <div className={`dropzone ${preview ? 'has-image' : ''}`}>
      <input className="photo-input" type="file" accept="image/jpeg,image/png" aria-label={preview ? 'Change selected photo' : 'Take a photo or choose one from your library'} onChange={selectFile} />
        <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" /><span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
        {preview ? <img src={preview} alt="Selected vehicle and parking-scene preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera /></span><h2>Frame the parking scene</h2><p>Show the vehicle, plate, and nearby road context.</p><small>JPEG or PNG · up to 15 MB</small></div>}
        {preview && <span className="replace"><ImagePlus />Change photo</span>}
    </div>
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions">
      <button className="primary" disabled={!file || processing} onClick={onProcess}>{processing ? <span className="spinner" /> : <ScanLine />} {processing ? 'Checking the scene…' : 'Analyze this photo'}</button>
      {file && <button className="icon-button" disabled={processing} onClick={onReset} aria-label="Remove selected image"><X /></button>}
    </div>
  </section>
}
