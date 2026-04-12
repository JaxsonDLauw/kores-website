import { useMemo, useState, type CSSProperties } from 'react'
import { useFetch } from '../hooks/useData'

type HealthData = {
  generated_at: string
  total_files: number
  canonical: number
  skills_count: number
  lint_warning_count: number
  objects_count?: number
}

type PendingData = {
  active: string[]
  blocked: string[]
}

type WIPData = {
  current_focus: string
}

type ObjectRecord = {
  id: string
}

export function CommandView() {
  const { data: health, loading: healthLoading } = useFetch<HealthData>('/data/health.json')
  const { data: pending, loading: pendingLoading } = useFetch<PendingData>('/data/pending.json')
  const { data: wip, loading: wipLoading } = useFetch<WIPData>('/data/wip.json')
  const { data: objects, loading: objectsLoading } = useFetch<ObjectRecord[]>('/data/objects.json')
  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({})

  const blockedItems = useMemo(() => {
    return (pending?.blocked ?? []).filter((item) => item.trim().toLowerCase() !== 'nothing currently blocked')
  }, [pending])

  const activeItems = pending?.active ?? []
  const focusParts = (wip?.current_focus ?? '')
    .split('|')
    .map((item) => item.trim())
    .filter(Boolean)

  const objectsCount = health?.objects_count ?? objects?.length ?? 0
  const lintCount = health?.lint_warning_count ?? 0
  const lintColor = lintCount === 0 ? 'var(--kores-highlight)' : lintCount < 50 ? '#C4913B' : '#D96C5F'
  const bootstrapLabel = formatRelativeTime(health?.generated_at)

  const isLoading = healthLoading || pendingLoading || wipLoading || objectsLoading

  const metrics = [
    { label: 'Files', value: formatNumber(health?.total_files) },
    { label: 'Canonical', value: formatNumber(health?.canonical) },
    { label: 'Skills', value: formatNumber(health?.skills_count) },
    { label: 'Objects', value: formatNumber(objectsCount) },
  ]

  return (
    <div style={{ height: '100%', display: 'grid', gridTemplateColumns: 'minmax(0, 1.15fr) minmax(340px, 0.85fr)', gap: '28px' }}>
      <section className="glass" style={{ padding: '32px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '14px', letterSpacing: '0.1em' }}>
          Current focus
        </p>
        {isLoading ? (
          <p style={mutedLoadingStyle}>Loading...</p>
        ) : focusParts.length > 0 ? (
          <>
            <h1 className="font-heading" style={{ fontSize: '44px', lineHeight: 1.05, color: 'var(--kores-light)', margin: '0 0 24px' }}>
              {focusParts[0]}
            </h1>
            {focusParts.length > 1 && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '28px' }}>
                {focusParts.slice(1).map((item) => (
                  <span key={item} className="tag-pill" style={{ fontSize: '11px', padding: '5px 10px' }}>
                    {item}
                  </span>
                ))}
              </div>
            )}
          </>
        ) : (
          <p style={mutedEmptyStyle}>No current focus captured in `wip.json`.</p>
        )}

        <div style={{ marginBottom: blockedItems.length > 0 ? '28px' : 0 }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
            Pending tasks
          </p>
          {isLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : activeItems.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {activeItems.map((item) => {
                const checked = Boolean(checkedItems[item])
                return (
                  <label
                    key={item}
                    style={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      gap: '12px',
                      padding: '14px 16px',
                      borderRadius: '10px',
                      border: '1px solid rgba(139,175,158,0.08)',
                      background: checked ? 'rgba(139,175,158,0.06)' : 'rgba(255,255,255,0.02)',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => {
                        setCheckedItems((current) => ({
                          ...current,
                          [item]: !current[item],
                        }))
                      }}
                      style={{
                        marginTop: '3px',
                        width: '16px',
                        height: '16px',
                        accentColor: 'var(--kores-accent)',
                        flexShrink: 0,
                      }}
                    />
                    <span
                      style={{
                        color: checked ? 'var(--color-text-dim)' : 'var(--kores-light)',
                        fontSize: '14px',
                        lineHeight: 1.5,
                        textDecoration: checked ? 'line-through' : 'none',
                      }}
                    >
                      {item}
                    </span>
                  </label>
                )
              })}
            </div>
          ) : (
            <p style={mutedEmptyStyle}>No active tasks in `pending.json`.</p>
          )}
          <p style={{ fontSize: '12px', color: '#5c7468', marginTop: '10px' }}>
            Changes are session-only. This checklist does not write back to the file yet.
          </p>
        </div>

        {blockedItems.length > 0 && (
          <div style={{ marginTop: '28px' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#C4913B', marginBottom: '12px', letterSpacing: '0.1em' }}>
              Blocked
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {blockedItems.map((item) => (
                <div
                  key={item}
                  style={{
                    padding: '14px 16px',
                    borderRadius: '10px',
                    border: '1px solid rgba(196,145,59,0.18)',
                    background: 'rgba(196,145,59,0.08)',
                    color: '#F0C98B',
                    fontSize: '14px',
                    lineHeight: 1.5,
                  }}
                >
                  {item}
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      <section style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '16px', letterSpacing: '0.1em' }}>
            Workspace health
          </p>
          {isLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '12px' }}>
              {metrics.map((metric) => (
                <div
                  key={metric.label}
                  style={{
                    padding: '16px',
                    borderRadius: '12px',
                    background: 'rgba(0,0,0,0.18)',
                    border: '1px solid rgba(139,175,158,0.08)',
                  }}
                >
                  <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '6px', letterSpacing: '0.1em' }}>
                    {metric.label}
                  </p>
                  <p className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', margin: 0, lineHeight: 1 }}>
                    {metric.value}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '8px', letterSpacing: '0.1em' }}>
            Retrieval benchmark
          </p>
          <p className="font-heading" style={{ fontSize: '38px', color: 'var(--kores-light)', margin: 0 }}>
            12 / 12
          </p>
        </div>

        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '8px', letterSpacing: '0.1em' }}>
            Lint warnings
          </p>
          {healthLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <p className="font-heading" style={{ fontSize: '38px', color: lintColor, margin: 0 }}>
              {formatNumber(lintCount)}
            </p>
          )}
        </div>

        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '8px', letterSpacing: '0.1em' }}>
            Last bootstrap
          </p>
          {healthLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <p style={{ fontSize: '18px', color: 'var(--kores-highlight)', margin: 0 }}>
              {bootstrapLabel}
            </p>
          )}
        </div>
      </section>
    </div>
  )
}

const mutedLoadingStyle = {
  color: '#5c7468',
  fontSize: '14px',
  margin: 0,
} satisfies CSSProperties

const mutedEmptyStyle = {
  color: '#5c7468',
  fontSize: '14px',
  fontStyle: 'italic',
  margin: 0,
} satisfies CSSProperties

function formatNumber(value: number | undefined) {
  return typeof value === 'number' ? value.toLocaleString() : '0'
}

function formatRelativeTime(value: string | undefined) {
  if (!value) return 'Bootstrapped time unavailable'

  const timestamp = new Date(value).getTime()
  if (Number.isNaN(timestamp)) return 'Bootstrapped time unavailable'

  const deltaMs = Date.now() - timestamp
  const minute = 60 * 1000
  const hour = 60 * minute
  const day = 24 * hour

  if (deltaMs < minute) return 'bootstrapped just now'
  if (deltaMs < hour) return `bootstrapped ${Math.floor(deltaMs / minute)} minutes ago`
  if (deltaMs < day) return `bootstrapped ${Math.floor(deltaMs / hour)} hours ago`
  return `bootstrapped ${Math.floor(deltaMs / day)} days ago`
}
