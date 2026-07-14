import { FormEvent, useState } from 'react'
import type { User } from '@supabase/supabase-js'
import { Check, LogOut, Mail, ShieldCheck, UserRound } from 'lucide-react'
import { supabase } from '../services/supabase'

export function SettingsView({ user }: { user: User }) {
  const currentName = typeof user.user_metadata.display_name === 'string' ? user.user_metadata.display_name : ''
  const [name, setName] = useState(currentName)
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setSaved(false); setError(null)
    const { error: updateError } = await supabase.auth.updateUser({ data: { display_name: name.trim() } })
    setBusy(false)
    if (updateError) setError(updateError.message)
    else setSaved(true)
  }

  return <section className="view settings-view" aria-labelledby="settings-title">
    <header className="view-header"><div><p className="eyebrow">Your ParkSight account</p><h1 id="settings-title">Settings</h1><p>Keep your account details up to date.</p></div></header>
    <section className="settings-card profile-card"><span className="avatar"><UserRound /></span><div><small>Signed in as</small><strong>{currentName || user.email?.split('@')[0]}</strong><span>{user.email}</span></div></section>
    <form className="settings-card settings-form" onSubmit={save}><label><span>Display name</span><input value={name} onChange={event => { setName(event.target.value); setSaved(false) }} placeholder="Your name" /></label>{error && <p className="inline-error" role="alert">{error}</p>}<button className="secondary" disabled={busy || !name.trim()}>{saved ? <><Check />Saved</> : busy ? 'Saving…' : 'Save name'}</button></form>
    <section className="settings-card privacy-card"><span><ShieldCheck /></span><div><h2>Private by default</h2><p>Database rules keep each scan visible only to the account that created it.</p></div></section>
    <div className="account-facts"><span><Mail />{user.email}</span><span><ShieldCheck />Secure account</span></div>
    <button className="signout-button" onClick={() => supabase.auth.signOut()}><LogOut />Sign out</button>
  </section>
}
