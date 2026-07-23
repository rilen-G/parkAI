import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { CloudOff, Info, ShieldCheck } from 'lucide-react'
import { getHealth, getParkingViolations, processImage } from './services/api'
import { supabase } from './services/supabase'
import type { Health, ParkingViolation, Result } from './types/detection'
import { AuthScreen } from './components/AuthScreen'
import { BottomNavigation, type AppTab } from './components/BottomNavigation'
import { ImageUploader } from './components/ImageUploader'
import { ProcessingIndicator } from './components/ProcessingIndicator'

const HistoryView = lazy(() => import('./components/HistoryView').then(module => ({ default: module.HistoryView })))
const ResultDetail = lazy(() => import('./components/ResultDetail').then(module => ({ default: module.ResultDetail })))
const SettingsView = lazy(() => import('./components/SettingsView').then(module => ({ default: module.SettingsView })))

export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [sessionLoading, setSessionLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<AppTab>('scan')
  const [historyVersion, setHistoryVersion] = useState(0)
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [parkingViolations, setParkingViolations] = useState<ParkingViolation[]>([])
  const [selectedViolationCodes, setSelectedViolationCodes] = useState<string[]>([])

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => { setSession(data.session); setSessionLoading(false) })
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => { setSession(nextSession); setSessionLoading(false) })
    return () => subscription.unsubscribe()
  }, [])

  useEffect(() => {
    if (!session) return
    getHealth().then(setHealth).catch(() => setHealth(null))
    getParkingViolations().then(setParkingViolations).catch(() => setParkingViolations([]))
  }, [session])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  const displayName = useMemo(() => {
    const value = session?.user.user_metadata.display_name
    return typeof value === 'string' && value.trim() ? value.trim() : session?.user.email?.split('@')[0] || 'there'
  }, [session])

  const select = (next: File) => {
    setError(null); setResult(null); setSelectedViolationCodes([])
    if (!['image/jpeg', 'image/png'].includes(next.type)) return setError('Use a JPEG, JPG, or PNG image.')
    if (next.size > 15 * 1024 * 1024) return setError('The image exceeds the 15 MB upload limit.')
    if (preview) URL.revokeObjectURL(preview)
    setFile(next); setPreview(URL.createObjectURL(next))
  }

  const reset = () => {
    if (preview) URL.revokeObjectURL(preview)
    setFile(null); setPreview(null); setResult(null); setError(null); setSelectedViolationCodes([])
    requestAnimationFrame(() => document.getElementById('scan-start')?.scrollIntoView({ behavior: 'smooth' }))
  }

  const process = async () => {
    if (!file || !session) return
    setBusy(true); setError(null)
    try {
      const nextResult = await processImage(file, session.access_token, selectedViolationCodes)
      setResult(nextResult)
      setHistoryVersion(value => value + 1)
      setTimeout(() => document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' }), 80)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Processing failed.')
    } finally { setBusy(false) }
  }

  const toggleViolation = (code: string) => setSelectedViolationCodes(current => current.includes(code) ? current.filter(item => item !== code) : [...current, code])
  const changeTab = (tab: AppTab) => { setActiveTab(tab); window.scrollTo({ top: 0, behavior: 'smooth' }) }

  if (sessionLoading) return <main className="app-loading"><span className="brand-lockup" aria-label="parkAI">park<span className="brand-ai">AI</span></span><span className="spinner dark" /><p>Opening parkAI…</p></main>
  if (!session) return <AuthScreen />
  const initial = displayName.charAt(0).toUpperCase()

  return <div className="app-shell">
    <header className="app-topbar"><button className="brand-lockup compact" onClick={() => changeTab('scan')} aria-label="parkAI scan home">park<span className="brand-ai">AI</span></button><div className="topbar-actions"><span className={`connection ${health ? 'online' : 'offline'}`} title={health ? 'Scan service ready' : 'Scan service offline'}>{health ? <ShieldCheck /> : <CloudOff />}<span>{health ? 'Ready' : 'Offline'}</span></span><button className="user-chip" onClick={() => changeTab('settings')} aria-label="Open account settings">{initial}</button></div></header>
    <main className="app-main"><Suspense fallback={<div className="view-loading" role="status"><span className="spinner dark" />Opening view…</div>}>
      {activeTab === 'scan' && <section className="view scan-view" id="scan-start" aria-labelledby="scan-title">
        <header className="scan-intro"><h1 id="scan-title">Detect the plate</h1><p>Upload a parking photo and select what parking violations you observed.</p></header>
        {health && (!health.plate_model_loaded || !health.ocr_available || !health.vehicle_model_loaded) && <div className="alert warning"><Info /><span>{!health.plate_model_loaded ? 'License detection is unavailable. Check the backend model setup.' : !health.ocr_available ? 'OCR is unavailable. Plate detection and reviewer-entered violations will still be saved.' : 'Vehicle scene checking is unavailable. Plate scanning will still work.'}</span></div>}
        <ImageUploader file={file} preview={preview} processing={busy} violations={parkingViolations} selectedViolationCodes={selectedViolationCodes} onFile={select} onViolationChange={toggleViolation} onProcess={process} onReset={reset} error={error} />
        {busy && <ProcessingIndicator />}
        {result && <ResultDetail result={result} onNewScan={reset} />}
      </section>}
      {activeTab === 'history' && <HistoryView refreshKey={historyVersion} onScan={() => changeTab('scan')} />}
      {activeTab === 'settings' && <SettingsView user={session.user} />}
    </Suspense></main>
    <BottomNavigation active={activeTab} onChange={changeTab} />
  </div>
}
