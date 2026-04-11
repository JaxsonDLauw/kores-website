import { useFetch } from '../hooks/useData'

type ActivityEntry = {
  date: string
  category: string
  title: string
  bullets: string[]
}

type ActivityData = {
  entries: ActivityEntry[]
}

export function ActivityFeed() {
  const { data } = useFetch<ActivityData>('/data/activity.json')

  if (!data) return (
    <div style={{ color: 'var(--kores-highlight)', opacity: 0.5, fontStyle: 'italic' }}>
      Loading activity logs...
    </div>
  )

  return (
    <div style={{ maxWidth: '800px' }}>
      <header style={{ marginBottom: '64px' }}>
        <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '8px' }}>
          Activity Log
        </h1>
        <p style={{ color: '#5c7468', fontSize: '14px' }}>
          The chronological heartbeat of the Kores Knowledge System development.
        </p>
      </header>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '48px' }}>
        {data.entries.map((entry, idx) => (
          <div key={idx} style={{ display: 'grid', gridTemplateColumns: '120px 1fr', gap: '40px' }}>
            <div style={{ position: 'relative' }}>
              <span style={{ 
                fontSize: '11px', 
                textTransform: 'uppercase', 
                color: '#5c7468', 
                letterSpacing: '0.1em',
                position: 'sticky',
                top: '24px'
              }}>
                {new Date(entry.date).toLocaleDateString('en-AU', {
                  day: '2-digit',
                  month: 'short',
                  year: 'numeric'
                })}
              </span>
            </div>

            <div style={{ borderLeft: '1px solid rgba(139,175,158,0.1)', paddingLeft: '40px', paddingBottom: '24px' }}>
              <div style={{ marginBottom: '16px' }}>
                <span className="tag-pill" style={{ fontSize: '10px', verticalAlign: 'middle', marginRight: '12px' }}>
                  {entry.category}
                </span>
                <h3 style={{ 
                  display: 'inline-block', 
                  fontSize: '18px', 
                  color: 'var(--kores-light)', 
                  fontWeight: 500,
                  margin: 0
                }}>
                  {entry.title}
                </h3>
              </div>

              <ul style={{ 
                listStyle: 'none', 
                padding: 0, 
                margin: 0, 
                display: 'flex', 
                flexDirection: 'column', 
                gap: '12px' 
              }}>
                {entry.bullets.map((bullet, i) => (
                  <li key={i} style={{ 
                    color: 'var(--kores-highlight)', 
                    fontSize: '14px', 
                    lineHeight: '1.6',
                    display: 'flex',
                    gap: '12px'
                  }}>
                    <span style={{ color: 'var(--kores-accent)', flexShrink: 0 }}>&mdash;</span>
                    <span>{bullet}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
