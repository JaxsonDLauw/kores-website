import { useEffect, useMemo, useState, type CSSProperties } from 'react'
import { useFetch } from '../hooks/useData'
import { getBenchmark, getLint, useApiStatus, type BenchmarkResult, type LintCategoryKey, type LintResult } from '../hooks/useApi'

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
  generated_at?: string
}

const lintDisplayCategories: Array<{ key: LintCategoryKey; label: string }> = [
  { key: 'orphaned_objects', label: 'Orphaned objects' },
  { key: 'broken_relations', label: 'Broken relations' },
  { key: 'broken_links', label: 'Broken links' },
]

export function BuildView() {
  const { data: activity, loading: activityLoading } = useFetch<ActivityData>('/data/activity.json')
  const { data: wip, loading: wipLoading } = useFetch<WIPData>('/data/wip.json')
  const { data: skills, loading: skillsLoading } = useFetch<Skill[]>('/data/skills.json')
  const { data: health, loading: healthLoading } = useFetch<HealthData>('/data/health.json')
  const apiStatus = useApiStatus()

  const [lintData, setLintData] = useState<LintResult | null>(null)
  const [lintLoading, setLintLoading] = useState(true)
  const [benchmarkData, setBenchmarkData] = useState<BenchmarkResult | null>(null)
  const [benchmarkLoading, setBenchmarkLoading] = useState(true)

  useEffect(() => {
    let active = true

    async function loadLint() {
      setLintLoading(true)
      try {
        const result = await getLint()
        if (active) {
          setLintData(result)
        }
      } finally {
        if (active) {
          setLintLoading(false)
        }
      }
    }

    async function loadBenchmark() {
      setBenchmarkLoading(true)
      try {
        const result = await getBenchmark()
        if (active) {
          setBenchmarkData(result)
        }
      } finally {
        if (active) {
          setBenchmarkLoading(false)
        }
      }
    }

    void loadLint()
    void loadBenchmark()

    return () => {
      active = false
    }
  }, [])

  const recentEntries = (activity?.entries ?? []).slice(0, 8)

  const topSkills = useMemo(() => {
    const records = skills ?? []
    const ranked = [
      ...records.filter((item) => item.skill_name.startsWith('kores-')),
      ...records.filter((item) => !item.skill_name.startsWith('kores-')),
    ]
    return ranked.slice(0, 5)
  }, [skills])

  const lintTotal = lintData?.total ?? health?.lint_warning_count ?? 0
  const warmTotal = benchmarkData?.warm_total ?? 12
  const coldTotal = benchmarkData?.cold_total ?? 12
  const orphanedObjectsCount = lintData?.categories.orphaned_objects.length ?? 0
  const brokenRelationsCount = lintData?.categories.broken_relations.length ?? 0
  const secretsCount = lintData?.categories.secrets.length ?? 0
  const lintTone = getLintTone(orphanedObjectsCount, brokenRelationsCount, secretsCount)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', height: '100%' }}>
      <section className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <div style={{ marginBottom: '18px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '16px', alignItems: 'center' }}>
            <div>
              <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
                Build state
              </h1>
              <p style={{ color: '#5c7468', fontSize: '13px', margin: 0 }}>
                Recent development moves, where to resume, and the tools most likely to help next.
              </p>
            </div>
            <ApiStatusBadge connected={apiStatus.connected} label={apiStatus.label} />
          </div>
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
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
              Benchmark
            </p>
            {benchmarkLoading ? (
              <p style={mutedLoadingStyle}>Loading...</p>
            ) : (
              <div style={{ display: 'grid', gap: '14px' }}>
                <ScoreBar label="Warm" value={warmTotal} color="#8baf9e" />
                <ScoreBar label="Cold" value={coldTotal} color="#C4913B" />
                <p style={{ color: '#5c7468', fontSize: '12px', margin: 0 }}>
                  {apiStatus.connected ? 'Live benchmark from runtime/benchmark.md' : 'Offline fallback: showing 12/12'}
                </p>
              </div>
            )}
          </div>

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
        </div>

        <div className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
            Lint breakdown
          </p>
          {lintLoading || healthLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <>
              <p style={{ color: '#A8C0B4', fontSize: '13px', lineHeight: 1.5, margin: '0 0 12px' }}>
                Most warnings are orphaned objects - typed objects with no inbound wiki links. These are expected in a growing workspace.
              </p>
              <p className="font-heading" style={{ fontSize: '42px', color: lintTone.color, margin: '0 0 14px' }}>
                {lintTotal.toLocaleString()}
              </p>
              <div style={{ display: 'grid', gap: '10px' }}>
                {lintDisplayCategories.map((category) => {
                  const issues = lintData?.categories[category.key] ?? []
                  return (
                    <details
                      key={category.key}
                      style={{
                        borderRadius: '10px',
                        border: '1px solid rgba(139,175,158,0.08)',
                        background: 'rgba(255,255,255,0.02)',
                        padding: '12px 14px',
                      }}
                    >
                      <summary style={{ cursor: 'pointer', listStyle: 'none', display: 'flex', justifyContent: 'space-between', gap: '12px' }}>
                        <span style={{ color: 'var(--kores-light)', fontSize: '14px' }}>{category.label}</span>
                        <span style={{ color: 'var(--kores-highlight)', fontFamily: 'monospace', fontSize: '13px' }}>
                          {issues.length}
                        </span>
                      </summary>
                      {issues.length > 0 ? (
                        <div style={{ marginTop: '12px', display: 'grid', gap: '8px' }}>
                          {issues.slice(0, 5).map((issue) => (
                            <p key={issue} style={{ color: '#A8C0B4', fontSize: '12px', margin: 0, lineHeight: 1.5 }}>
                              {issue}
                            </p>
                          ))}
                        </div>
                      ) : (
                        <p style={{ color: '#5c7468', fontSize: '12px', margin: '12px 0 0' }}>
                          {apiStatus.connected ? 'No issues in this category.' : 'Offline mode: issue details require the API server.'}
                        </p>
                      )}
                    </details>
                  )
                })}
              </div>
              {!apiStatus.connected && (
                <p style={{ color: '#5c7468', fontSize: '12px', margin: '12px 0 0' }}>
                  Fallback uses `health.json` lint count until the local API is running.
                </p>
              )}
            </>
          )}
        </div>
      </section>
    </div>
  )
}

function ApiStatusBadge({ connected, label }: { connected: boolean; label: string }) {
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '8px',
        color: connected ? 'var(--kores-highlight)' : '#F0C98B',
        fontSize: '12px',
      }}
    >
      <span
        style={{
          width: '8px',
          height: '8px',
          borderRadius: '50%',
          background: connected ? '#8baf9e' : '#C4913B',
        }}
      />
      {label}
    </span>
  )
}

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  const width = `${Math.max(0, Math.min(100, (value / 12) * 100))}%`

  return (
    <div style={{ display: 'grid', gap: '6px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', fontSize: '13px' }}>
        <span style={{ color: 'var(--kores-light)' }}>{label}</span>
        <span style={{ color: 'var(--kores-highlight)', fontFamily: 'monospace' }}>{value}/12</span>
      </div>
      <div style={{ height: '10px', borderRadius: '999px', background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
        <div style={{ width, height: '100%', background: color }} />
      </div>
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

function getLintTone(orphanedObjects: number, brokenRelations: number, secrets: number) {
  if (brokenRelations > 0 || secrets > 0) {
    return { color: '#D96C5F' }
  }
  if (orphanedObjects > 100) {
    return { color: '#C4913B' }
  }
  return { color: 'var(--kores-highlight)' }
}

function truncate(value: string, limit: number) {
  const compact = value.trim()
  if (compact.length <= limit) return compact
  return compact.slice(0, limit).trimEnd() + '...'
}
