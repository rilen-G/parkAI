import { useEffect, useState } from 'react'
import { ArrowRight, Clock3, RefreshCw, ScanLine } from 'lucide-react'
import { getHistory } from '../services/history'
import type { HistoryItem } from '../types/history'
import { ResultDetail } from './ResultDetail'

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(value))
}

export function HistoryView({ refreshKey, onScan }: { refreshKey: number; onScan: () => void }) {
  const [items, setItems] = useState<HistoryItem[]>([])
  const [selected, setSelected] = useState<HistoryItem | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true); setError(null)
    getHistory().then(setItems).catch(cause => setError(cause instanceof Error ? cause.message : 'History could not be loaded.')).finally(() => setLoading(false))
  }

  useEffect(load, [refreshKey])

  if (selected) return <ResultDetail result={selected.result} title={selected.plateText || 'Saved scan'} onBack={() => setSelected(null)} />

  return <section className="view history-view" aria-labelledby="history-title">
    <header className="view-header"><div><p className="eyebrow">Only you can see this</p><h1 id="history-title">Scan history</h1><p>Reopen any photo and its plate details.</p></div><button className="round-button" onClick={load} aria-label="Refresh history"><RefreshCw /></button></header>
    {loading && <div className="history-loading" role="status"><span className="spinner dark" />Loading your scans…</div>}
    {error && <div className="empty-state"><Clock3 /><h2>History is taking a break</h2><p>{error}</p><button className="secondary" onClick={load}>Try again</button></div>}
    {!loading && !error && items.length === 0 && <div className="empty-state"><span className="empty-icon"><ScanLine /></span><h2>Your first scan will land here</h2><p>Take a photo now, then come back anytime to review it.</p><button className="primary" onClick={onScan}>Start a scan</button></div>}
    {!loading && !error && items.length > 0 && <div className="history-list">{items.map(item => <button className="history-card" key={item.id} onClick={() => setSelected(item)}>
      <span className="history-thumb">{item.thumbnailUrl ? <img src={item.thumbnailUrl} alt="" /> : <ScanLine />}</span>
      <span className="history-copy"><small>{formatDate(item.processedAt)}</small><strong>{item.plateText || 'Plate not readable'}</strong><span>Record {item.id.slice(0, 8)}</span></span>
      <ArrowRight className="history-arrow" />
    </button>)}</div>}
  </section>
}
