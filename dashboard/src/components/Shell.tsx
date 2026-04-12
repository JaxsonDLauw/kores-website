import type { ReactNode } from 'react'
import { 
  LayoutDashboard, 
  Database, 
  GitBranch,
  Cpu, 
  Search, 
  Activity, 
  Zap 
} from 'lucide-react'

export type ViewKey = 'overview' | 'canonical' | 'objects' | 'skills' | 'retrieval' | 'activity' | 'status'

type NavItem = {
  key: ViewKey
  label: string
  icon: any
}

type ShellProps = {
  activeView: ViewKey
  onViewChange: (view: ViewKey) => void
  children: ReactNode
}

const navItems: NavItem[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'canonical', label: 'Canonical', icon: Database },
  { key: 'objects', label: 'Objects', icon: GitBranch },
  { key: 'skills', label: 'Skills', icon: Cpu },
  { key: 'retrieval', label: 'Retrieval', icon: Search },
  { key: 'activity', label: 'Activity', icon: Activity },
  { key: 'status', label: 'Status', icon: Zap },
]

export function Shell({ activeView, onViewChange, children }: ShellProps) {
  return (
    <>
      <aside className="sidebar glass">
        <div className="sidebar-header">
          <div className="sidebar-logo-main">Kores</div>
          <div className="sidebar-logo-sub">Knowledge OS</div>
        </div>

        <nav className="nav-list" role="menu">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = activeView === item.key
            return (
              <button
                key={item.key}
                role="menuitem"
                aria-current={isActive ? 'page' : undefined}
                className={`nav-item ${isActive ? 'active' : ''}`}
                onClick={() => onViewChange(item.key)}
                style={{ background: 'none', border: 'none', width: '100%', textAlign: 'left', font: 'inherit', cursor: 'pointer' }}
              >
                <Icon className="nav-icon" aria-hidden="true" />
                <span className="nav-label">{item.label}</span>
              </button>
            )
          })}
        </nav>

        <div className="sidebar-footer" aria-live="polite">
          7,851 files · 1,421 skills
        </div>
      </aside>

      <main className="layout-main">
        {children}
      </main>
    </>
  )
}
