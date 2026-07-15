import type { User } from '@supabase/supabase-js'
import { LogOut, UserRound } from 'lucide-react'
import { supabase } from '../services/supabase'

export function SettingsView({ user }: { user: User }) {
  const currentName = typeof user.user_metadata.display_name === 'string' ? user.user_metadata.display_name : ''

  return <section className="view settings-view" aria-labelledby="settings-title">
    <header className="view-header"><h1 id="settings-title">Settings</h1></header>
    <section className="settings-card profile-card"><span className="avatar"><UserRound /></span><div><small>Signed in as</small><strong>{currentName || user.email?.split('@')[0]}</strong><span>{user.email}</span></div></section>
    <button className="signout-button" onClick={() => supabase.auth.signOut()}><LogOut />Sign out</button>
  </section>
}
