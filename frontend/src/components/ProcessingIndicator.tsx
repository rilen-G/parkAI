export function ProcessingIndicator() {
  return <div className="processing" role="status" aria-live="polite"><div className="progress"><span /></div><div><strong>Checking the vehicle and parking context…</strong><p>Reading the plate, segmenting the scene, and applying three spatial rules.</p></div></div>
}
