import { useEffect } from 'react'
import { ArrowLeft, Image as ImageIcon } from 'lucide-react'
import type { Metadata, Result } from '../types/detection'
import { MetadataResult } from './MetadataResult'
import { PlateResult } from './PlateResult'
import { ViolationResult } from './ViolationResult'

const emptyMetadata: Metadata = {
  captured_at: null,
  latitude: null,
  longitude: null,
  gps_available: false,
  camera_make: null,
  camera_model: null,
  orientation: null,
  image_width: null,
  image_height: null,
  exif: {},
}

export function ResultDetail({ result, title = 'Scan complete', originalImageUrl, onBack, onNewScan }: { result: Result; title?: string; originalImageUrl?: string | null; onBack?: () => void; onNewScan?: () => void }) {
  const shouldAutoScroll = Boolean(onNewScan)
  const displayedOriginalImageUrl = originalImageUrl || result.original_image_url
  const metadata = result.metadata ?? emptyMetadata

  useEffect(() => {
    if (!shouldAutoScroll) return
    const frame = requestAnimationFrame(() => {
      document.getElementById('results')?.scrollIntoView({
        behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
        block: 'start',
      })
    })
    return () => cancelAnimationFrame(frame)
  }, [result.id, shouldAutoScroll])

  return <section id="results" className="results" aria-labelledby="results-title">
    <div className="results-head">
      {onBack && <button type="button" className="round-button" onClick={onBack} aria-label="Back to history"><ArrowLeft /></button>}
      <div><p className="result-context">{onBack ? 'Saved in your history' : 'Processing complete'}</p><h2 id="results-title">{title}</h2><span>{(result.processing.processing_time_ms / 1000).toFixed(1)} sec · {result.id.slice(0, 8)}</span></div>
    </div>
    {displayedOriginalImageUrl && <figure className="result-image"><img src={displayedOriginalImageUrl} alt="Original parking photo" decoding="async" /><figcaption><ImageIcon /> Original photo</figcaption></figure>}
    <PlateResult result={result} />
    <ViolationResult violations={result.violations} />
    <MetadataResult metadata={metadata} />
    {onNewScan && <button type="button" className="secondary new-capture" onClick={onNewScan}>Scan another image</button>}
  </section>
}
