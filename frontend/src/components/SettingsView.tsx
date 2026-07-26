import type { User } from '@supabase/supabase-js'
import { useState } from 'react'
import { LogOut, UserRound } from 'lucide-react'
import { supabase } from '../services/supabase'

export function SettingsView({ user }: { user: User }) {
  const currentName = typeof user.user_metadata.display_name === 'string' ? user.user_metadata.display_name : ''
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const signOut = async () => {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      const { error: signOutError } = await supabase.auth.signOut()
      if (signOutError) throw signOutError
    } catch {
      setError('You could not be signed out. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  return <section className="view settings-view" aria-labelledby="settings-title">
    <header className="view-header"><h1 id="settings-title">Settings</h1></header>
    <section className="settings-card profile-card"><span className="avatar"><UserRound /></span><div><small>Signed in as</small><strong>{currentName || user.email?.split('@')[0]}</strong><span>{user.email}</span></div></section>
    {error && <div className="alert error" role="alert">{error}</div>}
    <button type="button" className="signout-button" disabled={busy} onClick={signOut}>{busy ? <span className="spinner dark" /> : <LogOut />}{busy ? 'Signing out…' : 'Sign out'}</button>
  </section>
}
