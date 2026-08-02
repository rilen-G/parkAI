import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { CloudOff, Info, LoaderCircle, ShieldAlert, ShieldCheck } from 'lucide-react'
import { getHealth, getParkingViolations, processImage } from './services/api'
import { hydrateLiveResultImages } from './services/history'
import { supabase } from './services/supabase'
import type { Health, ParkingViolation, Result } from './types/detection'
import { AuthScreen } from './components/AuthScreen'
import { BottomNavigation, type AppTab } from './components/BottomNavigation'
import { ImageUploader } from './components/ImageUploader'

const HistoryView = lazy(() => import('./components/HistoryView').then(module => ({ default: module.HistoryView })))
const ResultDetail = lazy(() => import('./components/ResultDetail').then(module => ({ default: module.ResultDetail })))
const SettingsView = lazy(() => import('./components/SettingsView').then(module => ({ default: module.SettingsView })))

const preferredScrollBehavior = (): ScrollBehavior =>
  window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'

export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [sessionLoading, setSessionLoading] = useState(true)
  const [authStartupError, setAuthStartupError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<AppTab>('scan')
  const [tabChangeVersion, setTabChangeVersion] = useState(0)
  const [historyVersion, setHistoryVersion] = useState(0)
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [healthChecked, setHealthChecked] = useState(false)
  const [parkingViolations, setParkingViolations] = useState<ParkingViolation[]>([])
  const [parkingViolationsUnavailable, setParkingViolationsUnavailable] = useState(false)
  const [selectedViolationCodes, setSelectedViolationCodes] = useState<string[]>([])
  const appMainRef = useRef<HTMLElement | null>(null)
  const processingRef = useRef(false)
  const activeUserIdRef = useRef<string | null>(null)
  const previousUserIdRef = useRef<string | null>(null)

  useEffect(() => {
    let active = true
    const startupTimeout = window.setTimeout(() => {
      if (!active) return
      setSessionLoading(false)
      setAuthStartupError('Account access is taking too long. Check your connection, then reload the app.')
    }, 8_000)

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      if (!active) return
      window.clearTimeout(startupTimeout)
      activeUserIdRef.current = nextSession?.user.id ?? null
      setSession(nextSession)
      setSessionLoading(false)
      setAuthStartupError(null)
    })

    supabase.auth.getSession()
      .then(({ data, error: sessionError }) => {
        if (!active) return
        window.clearTimeout(startupTimeout)
        activeUserIdRef.current = data.session?.user.id ?? null
        setSession(data.session)
        setAuthStartupError(sessionError ? 'Your saved session could not be restored. Sign in again.' : null)
        setSessionLoading(false)
      })
      .catch(() => {
        if (!active) return
        window.clearTimeout(startupTimeout)
        setAuthStartupError('Account access could not be reached. Check your connection and try again.')
        setSessionLoading(false)
      })

    return () => {
      active = false
      window.clearTimeout(startupTimeout)
      subscription.unsubscribe()
    }
  }, [])

  useEffect(() => {
    const nextUserId = session?.user.id ?? null
    const previousUserId = previousUserIdRef.current
    activeUserIdRef.current = nextUserId
    previousUserIdRef.current = nextUserId

    if (!previousUserId || previousUserId === nextUserId) return
    if (preview) URL.revokeObjectURL(preview)
    processingRef.current = false
    setBusy(false)
    setFile(null)
    setPreview(null)
    setResult(null)
    setError(null)
    setSelectedViolationCodes([])
    setActiveTab('scan')
  }, [session?.user.id])

  useEffect(() => {
    if (!session) return
    let active = true
    setHealthChecked(false)
    setParkingViolationsUnavailable(false)
    getHealth()
      .then(value => { if (active) setHealth(value) })
      .catch(() => { if (active) setHealth(null) })
      .finally(() => { if (active) setHealthChecked(true) })
    getParkingViolations()
      .then(value => {
        if (!active) return
        setParkingViolations(value)
        setParkingViolationsUnavailable(value.length === 0)
      })
      .catch(() => {
        if (!active) return
        setParkingViolations([])
        setParkingViolationsUnavailable(true)
      })
    return () => { active = false }
  }, [session?.user.id])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  const displayName = useMemo(() => {
    const value = session?.user.user_metadata.display_name
    return typeof value === 'string' && value.trim() ? value.trim() : session?.user.email?.split('@')[0] || 'there'
  }, [session])

  const select = (next: File) => {
    setError(null); setResult(null); setSelectedViolationCodes([])
    if (!['image/jpeg', 'image/png'].includes(next.type) || next.size > 15 * 1024 * 1024) {
      if (preview) URL.revokeObjectURL(preview)
      setFile(null)
      setPreview(null)
      setError(!['image/jpeg', 'image/png'].includes(next.type)
        ? 'Use a JPEG, JPG, or PNG image.'
        : 'The image exceeds the 15 MB upload limit.')
      return
    }
    if (preview) URL.revokeObjectURL(preview)
    setFile(next); setPreview(URL.createObjectURL(next))
  }

  const reset = () => {
    if (preview) URL.revokeObjectURL(preview)
    setFile(null); setPreview(null); setResult(null); setError(null); setSelectedViolationCodes([])
    requestAnimationFrame(() => appMainRef.current?.scrollTo({ top: 0, behavior: preferredScrollBehavior() }))
  }

  const process = async () => {
    const selectedFile = file
    if (!selectedFile || !session || processingRef.current) return
    const requestUserId = session.user.id
    processingRef.current = true
    setBusy(true); setError(null)
    try {
      const nextResult = await processImage(selectedFile, session.access_token, selectedViolationCodes)
      if (activeUserIdRef.current !== requestUserId) return
      setResult(nextResult)
      setHistoryVersion(value => value + 1)
      void hydrateLiveResultImages(nextResult, requestUserId, selectedFile).then(hydratedResult => {
        if (activeUserIdRef.current !== requestUserId) return
        setResult(current => current?.id === nextResult.id ? hydratedResult : current)
      })
    } catch (cause) {
      if (activeUserIdRef.current === requestUserId) {
        setError(cause instanceof Error ? cause.message : 'Processing failed.')
      }
    } finally {
      processingRef.current = false
      if (activeUserIdRef.current === requestUserId) setBusy(false)
    }
  }

  const toggleViolation = (code: string) => setSelectedViolationCodes(current => current.includes(code) ? current.filter(item => item !== code) : [...current, code])
  const changeTab = (tab: AppTab) => {
    if (tab !== activeTab) {
      setActiveTab(tab)
      setTabChangeVersion(value => value + 1)
    }
    requestAnimationFrame(() => appMainRef.current?.scrollTo({ top: 0, behavior: preferredScrollBehavior() }))
  }

  if (sessionLoading) return <main className="app-loading"><span className="brand-lockup" aria-label="parkAI">park<span className="brand-ai">AI</span></span><span className="spinner dark" /><p>Opening parkAI…</p></main>
  if (!session) return <AuthScreen startupError={authStartupError} />
  const initial = displayName.charAt(0).toUpperCase()
  const serviceState = !healthChecked
    ? 'checking'
    : !health
      ? 'offline'
      : health.plate_model_loaded && health.ocr_available && health.vehicle_model_loaded
        ? 'ready'
        : 'limited'
  const serviceLabel = serviceState === 'checking' ? 'Checking' : serviceState === 'ready' ? 'Ready' : serviceState === 'limited' ? 'Limited' : 'Offline'
  const serviceTitle = serviceState === 'checking'
    ? 'Checking the scan service'
    : serviceState === 'ready'
      ? 'Scan service ready'
      : serviceState === 'limited'
        ? 'Some scan features are unavailable'
        : 'Scan service offline'

  return <div className="app-shell">
    <header className="app-topbar"><button type="button" className="brand-lockup compact" disabled={busy} onClick={() => changeTab('scan')} aria-label="parkAI scan home">park<span className="brand-ai">AI</span></button><div className="topbar-actions"><span className={`connection ${serviceState}`} title={serviceTitle}>{serviceState === 'checking' ? <LoaderCircle className="spin-icon" /> : serviceState === 'ready' ? <ShieldCheck /> : serviceState === 'limited' ? <ShieldAlert /> : <CloudOff />}<span>{serviceLabel}</span></span><button type="button" className="user-chip" disabled={busy} onClick={() => changeTab('settings')} aria-label="Open account settings">{initial}</button></div></header>
    <main className="app-main" ref={appMainRef}><Suspense fallback={<div className="view-loading" role="status"><span className="spinner dark" />Opening view…</div>}>
      <div key={`${activeTab}-${tabChangeVersion}`} className={`view-host ${tabChangeVersion ? 'tab-transition' : ''}`}>
        {activeTab === 'scan' && <section className="view scan-view" id="scan-start" aria-labelledby="scan-title">
          <header className="scan-intro"><h1 id="scan-title">Detect the plate</h1><p>Upload a parking photo and select what parking violations you observed.</p></header>
          {healthChecked && !health && <div className="alert warning" role="status"><CloudOff /><span>The scan service cannot be reached. Start the backend, then reload parkAI.</span></div>}
          {health && (!health.plate_model_loaded || !health.ocr_available || !health.vehicle_model_loaded) && <div className="alert warning" role="status"><Info /><span>{!health.plate_model_loaded ? 'License detection is unavailable. Check the backend model setup.' : !health.ocr_available ? 'OCR is unavailable. Plate detection and reviewer-entered violations will still be saved.' : 'Vehicle scene checking is unavailable. Plate scanning will still work.'}</span></div>}
          {parkingViolationsUnavailable && <div className="alert warning" role="status"><Info /><span>The parking checklist is unavailable. You can still scan the plate, but no observed rule can be attached until the service is restored.</span></div>}
          <ImageUploader file={file} preview={preview} processing={busy} completed={Boolean(result)} violations={parkingViolations} selectedViolationCodes={selectedViolationCodes} onFile={select} onViolationChange={toggleViolation} onProcess={process} onReset={reset} error={error} />
          {result && <ResultDetail result={result} originalImageUrl={preview} onNewScan={reset} />}
        </section>}
        {activeTab === 'history' && <HistoryView refreshKey={historyVersion} onScan={() => changeTab('scan')} />}
        {activeTab === 'settings' && <SettingsView user={session.user} />}
      </div>
    </Suspense></main>
    <BottomNavigation active={activeTab} disabled={busy} onChange={changeTab} />
  </div>
}
