import type { ReactNode } from 'react'
import { 
  Zap,
  Target,
  GitBranch,
} from 'lucide-react'
import { useApiStatus } from '../hooks/useApi'

export type ViewKey = 'command' | 'pipeline' | 'build'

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
  { key: 'command', label: 'Command', icon: Zap },
  { key: 'pipeline', label: 'Pipeline', icon: Target },
  { key: 'build', label: 'Build', icon: GitBranch },
]

export function Shell({ activeView, onViewChange, children }: ShellProps) {
  const apiStatus = useApiStatus()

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
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                width: '8px',
                height: '8px',
                borderRadius: '50%',
                background: apiStatus.connected ? '#8baf9e' : '#C4913B',
                boxShadow: apiStatus.connected ? '0 0 10px rgba(139,175,158,0.45)' : '0 0 10px rgba(196,145,59,0.35)',
              }}
            />
            {apiStatus.label}
          </span>
        </div>
      </aside>

      <main className="layout-main">
        {children}
      </main>
    </>
  )
}
