import { useRef, useState, type ChangeEvent } from 'react'
import { Camera, ImagePlus, ScanLine, X } from 'lucide-react'

interface Props { file: File | null; preview: string | null; processing: boolean; onFile: (file: File) => void; onProcess: () => void; onReset: () => void; error: string | null }

export function ImageUploader({ file, preview, processing, onFile, onProcess, onReset, error }: Props) {
  const [showSources, setShowSources] = useState(false)
  const cameraInput = useRef<HTMLInputElement>(null)
  const galleryInput = useRef<HTMLInputElement>(null)

  const selectFile = (event: ChangeEvent<HTMLInputElement>) => {
    const next = event.target.files?.[0]
    if (next) onFile(next)
    event.target.value = ''
  }

  return <section className="capture" aria-label="Vehicle photo">
    <div className="photo-picker">
      <button type="button" className={`dropzone ${preview ? 'has-image' : ''}`} aria-haspopup="dialog" aria-expanded={showSources} onClick={() => setShowSources(true)}>
        <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" /><span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
        {preview ? <img src={preview} alt="Selected vehicle preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera /></span><h2>Aim at the plate</h2><p>Take a new photo or choose one you already have.</p><small>JPEG or PNG · up to 15 MB</small></div>}
        {preview && <span className="replace"><ImagePlus />Change photo</span>}
      </button>
      <input ref={cameraInput} className="source-input" type="file" accept="image/jpeg,image/png" capture="environment" aria-label="Take a photo using the camera" onChange={selectFile} />
      <input ref={galleryInput} className="source-input" type="file" accept="image/jpeg,image/png" aria-label="Choose a photo from the gallery" onChange={selectFile} />
      {showSources && <div className="photo-source-menu" role="dialog" aria-label="Choose photo source">
        <div className="photo-source-heading"><strong>Add a photo</strong><button type="button" onClick={() => setShowSources(false)} aria-label="Close photo options"><X /></button></div>
        <button type="button" className="photo-source-option" onClick={() => { setShowSources(false); cameraInput.current?.click() }}><Camera /><span><strong>Take photo</strong><small>Use your phone camera</small></span></button>
        <button type="button" className="photo-source-option" onClick={() => { setShowSources(false); galleryInput.current?.click() }}><ImagePlus /><span><strong>Choose from gallery</strong><small>Select an existing image</small></span></button>
      </div>}
    </div>
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions">
      <button className="primary" disabled={!file || processing} onClick={onProcess}>{processing ? <span className="spinner" /> : <ScanLine />} {processing ? 'Reading the plate…' : 'Scan this photo'}</button>
      {file && <button className="icon-button" disabled={processing} onClick={onReset} aria-label="Remove selected image"><X /></button>}
    </div>
  </section>
}
