import { useEffect, useMemo, useState, type CSSProperties, type FormEvent } from 'react'
import { useFetch } from '../hooks/useData'
import {
  completePendingItem,
  queryWorkspace,
  runBootstrap,
  useApiStatus,
  type BootstrapResult,
  type QueryResult,
} from '../hooks/useApi'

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
  completed_today?: string[]
}

type WIPData = {
  current_focus: string
}

type ObjectRecord = {
  id: string
}

export function CommandView() {
  const { data: healthData, loading: healthLoading } = useFetch<HealthData>('/data/health.json')
  const { data: pending, loading: pendingLoading } = useFetch<PendingData>('/data/pending.json')
  const { data: wip, loading: wipLoading } = useFetch<WIPData>('/data/wip.json')
  const { data: objects, loading: objectsLoading } = useFetch<ObjectRecord[]>('/data/objects.json')
  const apiStatus = useApiStatus()

  const [pendingState, setPendingState] = useState<PendingData | null>(null)
  const [completingItem, setCompletingItem] = useState<string | null>(null)
  const [pendingError, setPendingError] = useState<string | null>(null)
  const [searchInput, setSearchInput] = useState('')
  const [searchResults, setSearchResults] = useState<QueryResult | null>(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState<string | null>(null)
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [bootstrapState, setBootstrapState] = useState<BootstrapResult | null>(null)
  const [bootstrapConfirming, setBootstrapConfirming] = useState(false)
  const [bootstrapRunning, setBootstrapRunning] = useState(false)
  const [bootstrapError, setBootstrapError] = useState<string | null>(null)
  const [healthOverride, setHealthOverride] = useState<HealthData | null>(null)

  const health = healthOverride ?? healthData
  const pendingSnapshot = pendingState ?? normalizePendingData(pending)

  useEffect(() => {
    if (pending) {
      setPendingState(normalizePendingData(pending))
    }
  }, [pending])

  const blockedItems = useMemo(() => {
    return pendingSnapshot.blocked.filter((item) => item.trim().toLowerCase() !== 'nothing currently blocked')
  }, [pendingSnapshot])

  const activeItems = pendingSnapshot.active
  const completedItems = pendingSnapshot.completed_today ?? []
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

  const hasSearchResults = Boolean(
    searchResults
    && (searchResults.files.length || searchResults.skills.length || searchResults.entities.length || searchResults.objects.length),
  )

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = searchInput.trim()
    setSubmittedQuery(query)
    setSearchError(null)
    setSearchResults(null)

    if (!query) {
      return
    }

    setSearching(true)
    try {
      const results = await queryWorkspace(query, 10)
      setSearchResults(results)
    } catch (error) {
      setSearchError(error instanceof Error ? error.message : 'Search failed')
    } finally {
      setSearching(false)
    }
  }

  async function handleBootstrap() {
    setBootstrapConfirming(false)
    setBootstrapRunning(true)
    setBootstrapError(null)

    try {
      const result = await runBootstrap()
      setBootstrapState(result)
      if (!result.success) {
        setBootstrapError(result.message)
        return
      }
      if (result.health) {
        setHealthOverride((current) => ({ ...(current ?? healthData ?? {}), ...result.health } as HealthData))
      }
    } catch (error) {
      setBootstrapError(error instanceof Error ? error.message : 'Bootstrap failed')
    } finally {
      setBootstrapRunning(false)
    }
  }

  async function handleComplete(item: string) {
    if (completingItem || completedItems.includes(item)) {
      return
    }

    setCompletingItem(item)
    setPendingError(null)

    try {
      const result = await completePendingItem(item)
      setPendingState((current) => ({
        active: result.active,
        blocked: current?.blocked ?? pendingSnapshot.blocked,
        completed_today: result.completed_today,
      }))
      if (!result.success) {
        setPendingError(`Couldn't complete "${item}" because it was not in the active list.`)
      }
    } catch (error) {
      setPendingError(error instanceof Error ? error.message : 'Failed to update checklist item')
    } finally {
      setCompletingItem(null)
    }
  }

  return (
    <div style={{ height: '100%', display: 'grid', gridTemplateColumns: 'minmax(0, 1.15fr) minmax(340px, 0.85fr)', gap: '28px' }}>
      <section className="glass" style={{ padding: '32px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)', overflow: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '16px', alignItems: 'center', marginBottom: '18px' }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', margin: 0, letterSpacing: '0.1em' }}>
            Workspace query
          </p>
          <ApiStatusBadge connected={apiStatus.connected} label={apiStatus.label} />
        </div>

        <form onSubmit={handleSearch} style={{ display: 'grid', gap: '12px', marginBottom: '28px' }}>
          <input
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Search files, skills, and objects"
            style={searchInputStyle}
          />
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', alignItems: 'center' }}>
            <p style={{ color: '#5c7468', fontSize: '12px', margin: 0 }}>
              Type a query and press Enter to search the workspace.
            </p>
            <button type="submit" style={secondaryButtonStyle}>
              Search
            </button>
          </div>
        </form>

        {searching && <p style={mutedLoadingStyle}>Searching...</p>}
        {!searching && searchError && <p style={errorTextStyle}>{searchError}</p>}
        {!searching && submittedQuery && !searchError && !hasSearchResults && (
          <p style={mutedEmptyStyle}>No results for '{submittedQuery}'</p>
        )}
        {!searching && hasSearchResults && searchResults && (
          <div style={{ display: 'grid', gap: '18px', marginBottom: '30px' }}>
            <ResultGroup
              title="Files"
              items={searchResults.files}
              renderItem={(item) => (
                <>
                  <p style={resultTitleStyle}>{item.title ?? item.relative_path ?? 'Untitled file'}</p>
                  <p style={resultMetaStyle}>{item.relative_path ?? 'File path unavailable'}</p>
                </>
              )}
            />
            <ResultGroup
              title="Skills"
              items={searchResults.skills}
              renderItem={(item) => (
                <>
                  <p style={resultTitleStyle}>{item.skill_name}</p>
                  <p style={resultMetaStyle}>{item.description ?? item.title ?? 'No description available'}</p>
                </>
              )}
            />
            <ResultGroup
              title="Entities"
              items={searchResults.entities}
              renderItem={(item) => (
                <>
                  <p style={resultTitleStyle}>{item.entity_name}</p>
                  <p style={resultMetaStyle}>{item.entity_type}</p>
                </>
              )}
            />
            <ResultGroup
              title="Objects"
              items={searchResults.objects}
              renderItem={(item) => (
                <>
                  <p style={resultTitleStyle}>{item.name}</p>
                  <p style={resultMetaStyle}>{item.entity_type}</p>
                </>
              )}
            />
          </div>
        )}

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
          ) : activeItems.length > 0 || completedItems.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {activeItems.map((item) => (
                <ChecklistItem
                  key={item}
                  item={item}
                  checked={false}
                  busy={completingItem === item}
                  onChange={() => void handleComplete(item)}
                />
              ))}
              {completedItems.map((item) => (
                <ChecklistItem
                  key={item}
                  item={item}
                  checked
                  busy={false}
                />
              ))}
            </div>
          ) : (
            <p style={mutedEmptyStyle}>No active tasks in `pending.json`.</p>
          )}
          {pendingError && <p style={{ ...errorTextStyle, marginTop: '10px' }}>{pendingError}</p>}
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
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', alignItems: 'center', marginBottom: '12px' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', margin: 0, letterSpacing: '0.1em' }}>
              Last bootstrap
            </p>
            {bootstrapRunning ? (
              <button
                type="button"
                disabled
                style={{
                  ...secondaryButtonStyle,
                  opacity: 0.65,
                  cursor: 'not-allowed',
                }}
              >
                Bootstrapping...
              </button>
            ) : bootstrapConfirming ? (
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <button type="button" onClick={handleBootstrap} style={accentButtonStyle}>
                  Confirm
                </button>
                <button type="button" onClick={() => setBootstrapConfirming(false)} style={secondaryButtonStyle}>
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setBootstrapConfirming(true)}
                style={secondaryButtonStyle}
              >
                Run bootstrap
              </button>
            )}
          </div>
          {healthLoading ? (
            <p style={mutedLoadingStyle}>Loading...</p>
          ) : (
            <p style={{ fontSize: '18px', color: 'var(--kores-highlight)', margin: '0 0 10px' }}>
              {bootstrapLabel}
            </p>
          )}
          {bootstrapState?.success && !bootstrapRunning && (
            <p style={{ fontSize: '13px', color: 'var(--kores-highlight)', margin: 0 }}>
              Bootstrapped {bootstrapState.duration_seconds.toFixed(1)}s ago
            </p>
          )}
          {bootstrapError && (
            <p style={{ ...errorTextStyle, marginTop: '10px' }}>
              {bootstrapError}
            </p>
          )}
        </div>
      </section>
    </div>
  )
}

function ChecklistItem({
  item,
  checked,
  busy,
  onChange,
}: {
  item: string
  checked: boolean
  busy: boolean
  onChange?: () => void
}) {
  const disabled = checked || busy || !onChange

  return (
    <label
      style={{
        display: 'flex',
        alignItems: 'flex-start',
        gap: '12px',
        padding: '14px 16px',
        borderRadius: '10px',
        border: '1px solid rgba(139,175,158,0.08)',
        background: checked ? 'rgba(139,175,158,0.06)' : 'rgba(255,255,255,0.02)',
        cursor: disabled ? 'default' : 'pointer',
        transition: 'all 0.2s ease',
        opacity: busy ? 0.7 : 1,
      }}
    >
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={() => onChange?.()}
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
}

function ResultGroup<T>({ title, items, renderItem }: { title: string; items: T[]; renderItem: (item: T) => React.ReactNode }) {
  if (items.length === 0) {
    return null
  }

  return (
    <div>
      <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '10px', letterSpacing: '0.1em' }}>
        {title}
      </p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {items.map((item, index) => (
          <div
            key={`${title}-${index}`}
            style={{
              padding: '14px 16px',
              borderRadius: '10px',
              background: 'rgba(255,255,255,0.02)',
              border: '1px solid rgba(139,175,158,0.08)',
            }}
          >
            {renderItem(item)}
          </div>
        ))}
      </div>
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

const errorTextStyle = {
  color: '#D96C5F',
  fontSize: '13px',
  margin: 0,
} satisfies CSSProperties

const resultTitleStyle = {
  color: 'var(--kores-light)',
  fontSize: '14px',
  margin: '0 0 4px',
} satisfies CSSProperties

const resultMetaStyle = {
  color: 'var(--kores-highlight)',
  fontSize: '13px',
  margin: 0,
  lineHeight: 1.45,
} satisfies CSSProperties

const searchInputStyle = {
  width: '100%',
  borderRadius: '12px',
  border: '1px solid rgba(139,175,158,0.14)',
  background: 'rgba(0,0,0,0.18)',
  color: 'var(--kores-light)',
  padding: '14px 16px',
  fontSize: '14px',
  outline: 'none',
} satisfies CSSProperties

const secondaryButtonStyle = {
  border: '1px solid rgba(139,175,158,0.14)',
  borderRadius: '999px',
  background: 'rgba(139,175,158,0.08)',
  color: 'var(--kores-light)',
  padding: '9px 14px',
  fontSize: '12px',
} satisfies CSSProperties

const accentButtonStyle = {
  border: '1px solid rgba(139,175,158,0.24)',
  borderRadius: '999px',
  background: 'var(--kores-accent)',
  color: '#13261C',
  padding: '9px 14px',
  fontSize: '12px',
  fontWeight: 600,
} satisfies CSSProperties

function formatNumber(value: number | undefined) {
  return typeof value === 'number' ? value.toLocaleString() : '0'
}

function normalizePendingData(value: PendingData | null | undefined): PendingData {
  return {
    active: value?.active ?? [],
    blocked: value?.blocked ?? [],
    completed_today: value?.completed_today ?? [],
  }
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
