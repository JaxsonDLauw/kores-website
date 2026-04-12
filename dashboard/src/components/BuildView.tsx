import { useMemo, type CSSProperties } from 'react'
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

type WIPData = {
  last_resume_point: string[]
}

type Skill = {
  skill_name: string
  description: string
}

type HealthData = {
  lint_warning_count: number
  warnings?: string[]
}

export function BuildView() {
  const { data: activity, loading: activityLoading } = useFetch<ActivityData>('/data/activity.json')
  const { data: wip, loading: wipLoading } = useFetch<WIPData>('/data/wip.json')
  const { data: skills, loading: skillsLoading } = useFetch<Skill[]>('/data/skills.json')
  const { data: health, loading: healthLoading } = useFetch<HealthData>('/data/health.json')

  const recentEntries = (activity?.entries ?? []).slice(0, 8)

  const topSkills = useMemo(() => {
    const records = skills ?? []
    const ranked = [
      ...records.filter((item) => item.skill_name.startsWith('kores-')),
      ...records.filter((item) => !item.skill_name.startsWith('kores-')),
    ]
    return ranked.slice(0, 5)
  }, [skills])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', height: '100%' }}>
      <section className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <div style={{ marginBottom: '18px' }}>
          <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
            Build state
          </h1>
          <p style={{ color: '#5c7468', fontSize: '13px', margin: 0 }}>
            Recent development moves, where to resume, and the tools most likely to help next.
          </p>
        </div>

        {activityLoading ? (
          <p style={mutedLoadingStyle}>Loading...</p>
        ) : recentEntries.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {recentEntries.map((entry) => {
              const badge = getCategoryBadge(entry.category)
              return (
                <div
                  key={`${entry.date}-${entry.title}`}
                  style={{
                    padding: '14px 16px',
                    borderRadius: '10px',
                    background: 'rgba(255,255,255,0.02)',
                    border: '1px solid rgba(139,175,158,0.08)',
                    display: 'grid',
                    gridTemplateColumns: '108px minmax(0, 1fr) auto',
                    gap: '14px',
                    alignItems: 'center',
                  }}
                >
                  <span style={{ fontSize: '12px', color: '#5c7468', fontFamily: 'monospace' }}>{entry.date}</span>
                  <span style={{ fontSize: '14px', color: 'var(--kores-light)', lineHeight: 1.4 }}>{entry.title}</span>
                  <span
                    className="tag-pill"
                    style={{
                      background: badge.background,
                      borderColor: badge.borderColor,
                      color: badge.color,
                      fontSize: '10px',
                      textTransform: 'uppercase',
                    }}
                  >
                    {entry.category}
                  </span>
                </div>
              )
            })}
          </div>
        ) : (
          <p style={mutedEmptyStyle}>No recent log entries are available in `activity.json`.</p>
        )}
      </section>

      <section className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
          Pick up here
        </p>
        {wipLoading ? (
          <p style={mutedLoadingStyle}>Loading...</p>
        ) : (wip?.last_resume_point ?? []).length > 0 ? (
          <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {wip?.last_resume_point.map((item) => (
              <li key={item} style={{ display: 'flex', alignItems: 'flex-start', gap: '10px', color: 'var(--kores-light)', fontSize: '14px', lineHeight: 1.5 }}>
                <span style={{ width: '5px', height: '5px', borderRadius: '50%', background: 'var(--kores-accent)', marginTop: '8px', flexShrink: 0 }} />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p style={mutedEmptyStyle}>No resume points are available in `wip.json`.</p>
        )}
      </section>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '24px', minHeight: 0 }}>
        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
            Top skills
          </p>
          {skillsLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : topSkills.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {topSkills.map((skill) => (
                <div
                  key={skill.skill_name}
                  style={{
                    padding: '14px 16px',
                    borderRadius: '10px',
                    background: 'rgba(255,255,255,0.02)',
                    border: '1px solid rgba(139,175,158,0.08)',
                  }}
                >
                  <p style={{ color: 'var(--kores-light)', fontSize: '14px', fontWeight: 600, margin: '0 0 6px' }}>{skill.skill_name}</p>
                  <p style={{ color: 'var(--kores-highlight)', fontSize: '13px', margin: 0, lineHeight: 1.45 }}>
                    {truncate(skill.description, 80)}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p style={mutedEmptyStyle}>No skill data is available in `skills.json`.</p>
          )}
        </div>

        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
            Lint summary
          </p>
          {healthLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <>
              <p className="font-heading" style={{ fontSize: '42px', color: getLintColor(health?.lint_warning_count ?? 0), margin: '0 0 10px' }}>
                {(health?.lint_warning_count ?? 0).toLocaleString()}
              </p>
              {health?.warnings && health.warnings.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {summarizeWarnings(health.warnings).map((item) => (
                    <div key={item.label} style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', color: 'var(--kores-highlight)', fontSize: '13px' }}>
                      <span>{item.label}</span>
                      <span style={{ fontFamily: 'monospace' }}>{item.count}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: 'var(--kores-highlight)', fontSize: '14px', lineHeight: 1.5, margin: 0 }}>
                  Run <code>python run.py lint</code> to see details.
                </p>
              )}
            </>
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

function getCategoryBadge(category: string) {
  const normalized = category.trim().toLowerCase()
  if (normalized === 'feature' || normalized === 'milestone') {
    return {
      background: 'rgba(139,175,158,0.14)',
      borderColor: 'rgba(139,175,158,0.18)',
      color: 'var(--kores-highlight)',
    }
  }
  if (normalized === 'fix') {
    return {
      background: 'rgba(196,145,59,0.12)',
      borderColor: 'rgba(196,145,59,0.18)',
      color: '#F0C98B',
    }
  }
  if (normalized === 'docs') {
    return {
      background: 'rgba(122,148,134,0.12)',
      borderColor: 'rgba(122,148,134,0.18)',
      color: '#A8C0B4',
    }
  }
  return {
    background: 'rgba(255,255,255,0.05)',
    borderColor: 'rgba(139,175,158,0.12)',
    color: 'var(--kores-light)',
  }
}

function getLintColor(count: number) {
  if (count === 0) return 'var(--kores-highlight)'
  if (count < 50) return '#C4913B'
  return '#D96C5F'
}

function truncate(value: string, limit: number) {
  const compact = value.trim()
  if (compact.length <= limit) return compact
  return compact.slice(0, limit).trimEnd() + '...'
}

function summarizeWarnings(warnings: string[]) {
  const counts = new Map<string, number>()

  warnings.forEach((warning) => {
    const label = warning.split(':')[0] || 'Other'
    counts.set(label, (counts.get(label) ?? 0) + 1)
  })

  return Array.from(counts.entries())
    .map(([label, count]) => ({ label, count }))
    .sort((left, right) => right.count - left.count)
}
