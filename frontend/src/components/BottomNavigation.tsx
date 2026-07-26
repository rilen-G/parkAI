import { Clock3, ScanLine, Settings2 } from 'lucide-react'

export type AppTab = 'scan' | 'history' | 'settings'

export function BottomNavigation({ active, disabled = false, onChange }: { active: AppTab; disabled?: boolean; onChange: (tab: AppTab) => void }) {
  const items = [
    { id: 'scan' as const, label: 'Scan', icon: ScanLine },
    { id: 'history' as const, label: 'History', icon: Clock3 },
    { id: 'settings' as const, label: 'Settings', icon: Settings2 },
  ]
  return <nav className="bottom-nav" aria-label="Primary navigation">
    {items.map(item => {
      const Icon = item.icon
      return <button type="button" key={item.id} disabled={disabled} className={active === item.id ? 'active' : ''} aria-current={active === item.id ? 'page' : undefined} onClick={() => onChange(item.id)}><Icon /><span>{item.label}</span></button>
    })}
  </nav>
}
