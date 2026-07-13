import { Camera, ImagePlus, RotateCcw, ScanLine } from 'lucide-react'
interface Props { file: File | null; preview: string | null; processing: boolean; onFile: (file: File) => void; onProcess: () => void; onReset: () => void; error: string | null }
export function ImageUploader({ file, preview, processing, onFile, onProcess, onReset, error }: Props) {
  return <section className="capture" aria-labelledby="capture-title">
    <div className="section-heading"><div><h2 id="capture-title">Choose a vehicle photo</h2><p>Keep the plate sharp, level, and well lit.</p></div></div>
    <label className={`dropzone ${preview ? 'has-image' : ''}`}><input type="file" accept="image/jpeg,image/png" capture="environment" onChange={event => { const next = event.target.files?.[0]; if (next) onFile(next) }} />
      {preview ? <img src={preview} alt="Selected vehicle preview" /> : <div className="empty-upload"><span className="camera-icon"><Camera aria-hidden="true" /></span><strong>Take photo or choose image</strong><span>JPEG or PNG · up to 15 MB</span></div>}
      {preview && <span className="replace"><ImagePlus size={18} /> Replace image</span>}
    </label>
    {file && <div className="file-row"><span><ImagePlus size={18} /><span><strong>{file.name}</strong><small>{(file.size / 1024 / 1024).toFixed(1)} MB</small></span></span><button className="icon-button" onClick={onReset} aria-label="Remove selected image"><RotateCcw size={19} /></button></div>}
    {error && <div className="alert error" role="alert">{error}</div>}
    <div className="actions"><button className="primary" disabled={!file || processing} onClick={onProcess}>{processing ? <span className="spinner" /> : <ScanLine size={20} />} {processing ? 'Reading plate…' : 'Detect and read plate'}</button>{file && <button className="secondary" disabled={processing} onClick={onReset}>Clear</button>}</div>
  </section>
}
