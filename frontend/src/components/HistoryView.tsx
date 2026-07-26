import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, Clock3, RefreshCw, ScanLine } from 'lucide-react'
import { getHistory } from '../services/history'
import type { HistoryItem } from '../types/history'
import { ResultDetail } from './ResultDetail'

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' }).format(date)
}

export function HistoryView({ refreshKey, onScan }: { refreshKey: number; onScan: () => void }) {
  const [items, setItems] = useState<HistoryItem[]>([])
  const [selected, setSelected] = useState<HistoryItem | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const requestVersion = useRef(0)

  const load = useCallback(() => {
    const currentRequest = ++requestVersion.current
    setLoading(true); setError(null)
    getHistory()
      .then(nextItems => {
        if (requestVersion.current === currentRequest) setItems(nextItems)
      })
      .catch(cause => {
        if (requestVersion.current === currentRequest) setError(cause instanceof Error ? cause.message : 'History could not be loaded.')
      })
      .finally(() => {
        if (requestVersion.current === currentRequest) setLoading(false)
      })
  }, [])

  useEffect(() => {
    load()
    return () => { requestVersion.current += 1 }
  }, [load, refreshKey])

  if (selected) return <ResultDetail result={selected.result} title={selected.plateText || 'Saved scan'} onBack={() => setSelected(null)} />

  return <section className="view history-view" aria-labelledby="history-title">
    <header className="view-header"><h1 id="history-title">Scan History</h1><button type="button" className={`round-button ${loading ? 'is-loading' : ''}`} disabled={loading} onClick={load} aria-label={loading ? 'Refreshing history' : 'Refresh history'}><RefreshCw /></button></header>
    {loading && <div className="history-skeleton" role="status" aria-label="Loading your scans">{[0, 1, 2].map(item => <div className="history-skeleton-row" key={item}><span /><div><i /><i /></div></div>)}</div>}
    {!loading && error && <div className="empty-state"><Clock3 /><h2>History is taking a break</h2><p>{error}</p><button type="button" className="secondary" onClick={load}>Try again</button></div>}
    {!loading && !error && items.length === 0 && <div className="empty-state"><span className="empty-icon"><ScanLine /></span><h2>Your first scan will land here</h2><p>Take a photo now, then come back anytime to review it.</p><button type="button" className="primary" onClick={onScan}>Start a scan</button></div>}
    {!loading && !error && items.length > 0 && <div className="history-list">{items.map(item => <button type="button" className="history-card" key={item.id} onClick={() => setSelected(item)}>
      <span className="history-thumb">{item.thumbnailUrl ? <img src={item.thumbnailUrl} alt="" loading="lazy" decoding="async" /> : <ScanLine />}</span>
      <span className="history-copy"><small>{formatDate(item.processedAt)}</small><strong>{item.plateText || 'Plate not readable'}</strong></span>
      <ArrowRight className="history-arrow" />
    </button>)}</div>}
  </section>
}
