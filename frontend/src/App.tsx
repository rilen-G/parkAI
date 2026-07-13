import { useEffect, useState } from 'react'
import { CloudOff, Info, ShieldCheck } from 'lucide-react'
import { getHealth, processImage } from './services/api'
import type { Health, Result } from './types/detection'
import { ImageUploader } from './components/ImageUploader'
import { ProcessingIndicator } from './components/ProcessingIndicator'
import { PlateResult } from './components/PlateResult'
import { MetadataResult } from './components/MetadataResult'

export default function App() {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)

  useEffect(() => { getHealth().then(setHealth).catch(() => setHealth(null)) }, [])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  const select = (next: File) => {
    setError(null); setResult(null)
    if (!['image/jpeg', 'image/png'].includes(next.type)) return setError('Use a JPEG, JPG, or PNG image.')
    if (next.size > 15 * 1024 * 1024) return setError('The image exceeds the 15 MB upload limit.')
    if (preview) URL.revokeObjectURL(preview)
    setFile(next); setPreview(URL.createObjectURL(next))
  }
  const reset = () => {
    if (preview) URL.revokeObjectURL(preview)
    setFile(null); setPreview(null); setResult(null); setError(null)
  }
  const process = async () => {
    if (!file) return
    setBusy(true); setError(null)
    try {
      setResult(await processImage(file))
      setTimeout(() => document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' }), 50)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Processing failed.')
    } finally { setBusy(false) }
  }

  return <>
    <header className="topbar">
      <a className="brand" href="#top"><span>PS</span><div><strong>ParkSight</strong><small>Plate reader</small></div></a>
      <span className={`connection ${health ? 'online' : 'offline'}`}>{health ? <ShieldCheck /> : <CloudOff />}{health ? 'Ready' : 'Offline'}</span>
    </header>
    <main id="top">
      <section className="intro"><h1>Read a license plate</h1><p>Take or choose a clear vehicle photo. ParkSight detects the plate and reads its text.</p></section>
      {health && (!health.plate_model_loaded || !health.ocr_available) && <div className="alert warning"><Info /><span>{!health.plate_model_loaded ? 'License detection is unavailable. Check the backend model setup.' : 'OCR is unavailable. Detection will still run, but plate text cannot be read.'}</span></div>}
      <ImageUploader file={file} preview={preview} processing={busy} onFile={select} onProcess={process} onReset={reset} error={error} />
      {busy && <ProcessingIndicator />}
      {result && <div id="results" className="results">
        <div className="results-head"><div><h2>Result</h2><p>Processed in {(result.processing.processing_time_ms / 1000).toFixed(1)} seconds · ID {result.id.slice(0, 8)}</p></div></div>
        {result.warnings.length > 0 && <details className="review-notes"><summary><Info /> Review {result.warnings.length} note{result.warnings.length === 1 ? '' : 's'}</summary><ul>{result.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul></details>}
        <PlateResult result={result} />
        <MetadataResult metadata={result.metadata} />
        {result.violations.available && <details className="result-section optional-results"><summary>Additional model results</summary><p>{result.violations.message}</p></details>}
        <button className="primary new-capture" onClick={reset}>Scan another image</button>
      </div>}
    </main>
    <footer>Images are processed by your configured backend. Always verify OCR text against the photo.</footer>
  </>
}
