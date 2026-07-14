import { FormEvent, useState } from 'react'
import { ArrowRight, Eye, EyeOff, ScanLine, ShieldCheck } from 'lucide-react'
import { supabase, supabaseConfigured } from '../services/supabase'

type Mode = 'signin' | 'signup'

export function AuthScreen() {
  const [mode, setMode] = useState<Mode>('signin')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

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
    if (mode === 'signup' && !name.trim()) return setError('Enter the name you want ParkSight to use.')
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
        if (!data.session) setNotice('Check your inbox to confirm your email, then come back to sign in.')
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
    <section className="auth-story" aria-labelledby="auth-title">
      <div className="brand-lockup"><span className="brand-mark"><ScanLine /></span><span>ParkSight</span></div>
      <div className="auth-illustration" aria-hidden="true">
        <span className="focus-corner corner-tl" /><span className="focus-corner corner-tr" />
        <span className="focus-corner corner-bl" /><span className="focus-corner corner-br" />
        <div className="plate-sample"><small>Scan ready</small><strong>YOUR PLATE</strong></div>
      </div>
      <p className="eyebrow">Your private scan log</p>
      <h1 id="auth-title">Spot it now.<br />Find it later.</h1>
      <p>Each scan is saved to your account, ready whenever you need to look back.</p>
    </section>

    <section className="auth-card">
      <div className="auth-tabs" role="tablist" aria-label="Account access">
        <button role="tab" aria-selected={mode === 'signin'} onClick={() => switchMode('signin')}>Sign in</button>
        <button role="tab" aria-selected={mode === 'signup'} onClick={() => switchMode('signup')}>Create account</button>
      </div>
      <form onSubmit={submit}>
        {mode === 'signup' && <label><span>Your name</span><input autoComplete="name" value={name} onChange={event => setName(event.target.value)} placeholder="How should we greet you?" /></label>}
        <label><span>Email address</span><input required type="email" autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com" /></label>
        <label><span>Password</span><span className="password-field"><input required minLength={8} type={showPassword ? 'text' : 'password'} autoComplete={mode === 'signup' ? 'new-password' : 'current-password'} value={password} onChange={event => setPassword(event.target.value)} placeholder="At least 8 characters" /><button type="button" onClick={() => setShowPassword(value => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff /> : <Eye />}</button></span></label>
        {error && <div className="form-message error-message" role="alert">{error}</div>}
        {notice && <div className="form-message notice-message" role="status">{notice}</div>}
        <button className="primary auth-submit" disabled={busy}>{busy ? <span className="spinner" /> : <>{mode === 'signup' ? 'Create my account' : 'Sign in'}<ArrowRight /></>}</button>
      </form>
      <p className="privacy-note"><ShieldCheck /> Your scan history is only visible to your account.</p>
    </section>
  </main>
}
