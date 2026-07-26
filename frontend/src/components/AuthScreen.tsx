import { FormEvent, useEffect, useState } from 'react'
import { ArrowRight, Eye, EyeOff } from 'lucide-react'
import { supabase, supabaseConfigured } from '../services/supabase'

type Mode = 'signin' | 'signup'

export function AuthScreen({ startupError = null }: { startupError?: string | null }) {
  const [mode, setMode] = useState<Mode>('signin')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(startupError)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (startupError) setError(startupError)
  }, [startupError])

  const switchMode = (next: Mode) => {
    setMode(next)
    setError(null)
    setNotice(null)
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setNotice(null)
    if (!supabaseConfigured) return setError('Supabase frontend settings are missing.')
    if (mode === 'signup' && !name.trim()) return setError('Enter the name you want parkAI to use.')
    if (password.length < 8) return setError('Use at least 8 characters for your password.')
    setBusy(true)
    try {
      if (mode === 'signup') {
        const { data, error: signUpError } = await supabase.auth.signUp({
          email: email.trim(),
          password,
          options: { data: { display_name: name.trim() } },
        })
        if (signUpError) throw signUpError
        if (!data.session) {
          setMode('signin')
          setPassword('')
          setNotice('Check your inbox to confirm your email, then sign in here.')
        }
      } else {
        const { error: signInError } = await supabase.auth.signInWithPassword({ email: email.trim(), password })
        if (signInError) throw signInError
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Account access failed. Try again.')
    } finally {
      setBusy(false)
    }
  }

  return <main className="auth-screen">
    <div className="auth-panel">
      <h1 className="auth-brand" aria-label="parkAI">park<span className="brand-ai">AI</span></h1>
      <section className="auth-card">
        <div className="auth-tabs" role="group" aria-label="Account access">
          <button type="button" aria-pressed={mode === 'signin'} onClick={() => switchMode('signin')}>Sign in</button>
          <button type="button" aria-pressed={mode === 'signup'} onClick={() => switchMode('signup')}>Create account</button>
        </div>
        <form onSubmit={submit} aria-busy={busy}>
          {mode === 'signup' && <label><span>Your name</span><input required maxLength={80} disabled={busy} autoComplete="name" value={name} onChange={event => setName(event.target.value)} placeholder="How should we greet you?" /></label>}
          <label><span>Email address</span><input required maxLength={254} disabled={busy} type="email" autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com" /></label>
          <label><span>Password</span><span className="password-field"><input required minLength={8} disabled={busy} type={showPassword ? 'text' : 'password'} autoComplete={mode === 'signup' ? 'new-password' : 'current-password'} value={password} onChange={event => setPassword(event.target.value)} placeholder="At least 8 characters" /><button type="button" disabled={busy} onClick={() => setShowPassword(value => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff /> : <Eye />}</button></span></label>
          {error && <div className="form-message error-message" role="alert">{error}</div>}
          {notice && <div className="form-message notice-message" role="status">{notice}</div>}
          <button type="submit" className="primary auth-submit" disabled={busy}>{busy ? <span className="spinner" /> : <>{mode === 'signup' ? 'Create my account' : 'Sign in'}<ArrowRight /></>}</button>
        </form>
      </section>
    </div>
  </main>
}
