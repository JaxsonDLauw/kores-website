import { useFetch } from '../hooks/useData'
import { CheckCircle, AlertTriangle, Clock } from 'lucide-react'

type HealthData = {
  generated_at: string
  total_files: number
  lint_warning_count: number
  warnings: string[]
}

type PendingData = {
  active: string[]
  blocked: string[]
}

type WIPData = {
  current_focus: string
  last_resume_point: string[]
}

export function StatusPanel() {
  const { data: health } = useFetch<HealthData>('/data/health.json')
  const { data: pending } = useFetch<PendingData>('/data/pending.json')
  const { data: wip } = useFetch<WIPData>('/data/wip.json')

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '40px' }}>
      {/* System Integrity */}
      <section>
        <h2 className="font-heading" style={{ fontSize: '24px', color: 'var(--kores-light)', marginBottom: '24px' }}>System Integrity</h2>
        <div style={{ background: 'rgba(139,175,158,0.05)', borderRadius: '12px', padding: '24px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '24px' }}>
            <div style={{ 
              width: '48px', height: '48px', borderRadius: '50%', background: 'rgba(139,175,158,0.1)', 
              display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--kores-accent)' 
            }}>
              <CheckCircle size={24} />
            </div>
            <div>
              <p style={{ fontSize: '14px', color: 'var(--kores-light)', fontWeight: 500 }}>Corpus Integrity Nominal</p>
              <p style={{ fontSize: '11px', color: '#5c7468' }}>Last verified: {health ? new Date(health.generated_at).toLocaleTimeString() : '...'}</p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div style={{ padding: '16px', borderRadius: '8px', background: 'rgba(0,0,0,0.2)' }}>
              <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '4px' }}>Lint Status</p>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '18px', color: (health?.lint_warning_count || 0) > 0 ? '#C4913B' : 'var(--kores-highlight)' }}>
                  {health?.lint_warning_count || 0} Warnings
                </span>
                {(health?.lint_warning_count || 0) > 0 && <AlertTriangle size={14} color="#C4913B" />}
              </div>
            </div>
            <div style={{ padding: '16px', borderRadius: '8px', background: 'rgba(0,0,0,0.2)' }}>
              <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '4px' }}>Sync Delay</p>
              <p style={{ fontSize: '18px', color: 'var(--kores-highlight)' }}>0.42ms</p>
            </div>
          </div>
        </div>
      </section>

      {/* Active Processes */}
      <section>
        <h2 className="font-heading" style={{ fontSize: '24px', color: 'var(--kores-light)', marginBottom: '24px' }}>Active Focus</h2>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {wip?.current_focus && (
            <div style={{ padding: '16px', borderRadius: '8px', border: '1px solid rgba(139,175,158,0.1)', background: 'rgba(255,255,255,0.02)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                <span style={{ fontSize: '13px', color: 'var(--kores-light)' }}>{wip.current_focus.split('|')[0].trim()}</span>
                <span style={{ fontSize: '11px', color: 'var(--kores-accent)', textTransform: 'uppercase' }}>IN PROGRESS</span>
              </div>
              <div style={{ height: '2px', background: 'rgba(139,175,158,0.1)', borderRadius: '1px' }}>
                <div style={{ height: '100%', width: '100%', background: 'var(--kores-accent)' }} />
              </div>
            </div>
          )}
          {wip?.last_resume_point.slice(0, 2).map((item, i) => (
            <div key={i} style={{ padding: '16px', borderRadius: '8px', border: '1px solid rgba(139,175,158,0.05)', background: 'rgba(255,255,255,0.01)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                <span style={{ fontSize: '12px', color: 'var(--kores-highlight)' }}>{item}</span>
                <span style={{ fontSize: '9px', color: '#5c7468', textTransform: 'uppercase' }}>RESUME POINT</span>
              </div>
            </div>
          ))}
          {!wip?.current_focus && <p style={{ color: '#5c7468', fontSize: '13px', fontStyle: 'italic' }}>No active background processes.</p>}
        </div>
      </section>

      {/* Operational Backlog */}
      <section style={{ gridColumn: 'span 2' }}>
        <h2 className="font-heading" style={{ fontSize: '24px', color: 'var(--kores-light)', marginBottom: '24px' }}>Operational Backlog</h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          {pending?.active.map((task, i) => (
            <div key={i} style={{ 
              display: 'flex', alignItems: 'flex-start', gap: '16px', padding: '16px', 
              borderRadius: '8px', border: '1px solid rgba(139,175,158,0.05)', background: 'rgba(0,0,0,0.1)'
            }}>
              <Clock size={16} style={{ color: '#C4913B', marginTop: '2px', flexShrink: 0 }} />
              <div>
                <p style={{ fontSize: '13px', color: 'var(--kores-highlight)', lineHeight: '1.4' }}>{task}</p>
                <span style={{ 
                  fontSize: '9px', textTransform: 'uppercase', padding: '2px 6px', 
                  borderRadius: '4px', background: 'rgba(196,145,59,0.1)', color: '#C4913B', 
                  marginTop: '8px', display: 'inline-block' 
                }}>
                  active task
                </span>
              </div>
            </div>
          ))}
          {!pending?.active.length && <p style={{ color: '#5c7468', fontSize: '13px', fontStyle: 'italic', gridColumn: 'span 2' }}>Backlog clear.</p>}
        </div>
      </section>
    </div>
  )
}
