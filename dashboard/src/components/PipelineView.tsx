import { useMemo, type CSSProperties } from 'react'
import { useFetch } from '../hooks/useData'

type PendingData = {
  active: string[]
}

type LeadObject = {
  id: string
  entity_type: string
  name: string
  properties?: Record<string, unknown>
  metadata?: {
    source_path?: string
  }
}

type LeadCard = {
  id: string
  name: string
  status: string
  contactRoute: string
  dateContacted: string
}

export function PipelineView() {
  const { data: objects, loading: objectsLoading } = useFetch<LeadObject[]>('/data/objects.json')
  const { data: pending, loading: pendingLoading } = useFetch<PendingData>('/data/pending.json')

  const activeLeads = useMemo<LeadCard[]>(() => {
    return (objects ?? [])
      .filter((item) => item.entity_type === 'lead')
      .filter((item) => isActiveLeadPath(item.metadata?.source_path))
      .map((item) => ({
        id: item.id,
        name: item.name || 'Untitled lead',
        status: stringProperty(item.properties, 'status') || 'Draft',
        contactRoute: stringProperty(item.properties, 'best contact route') || 'Not set',
        dateContacted: stringProperty(item.properties, 'date contacted') || 'Not contacted',
      }))
      .sort((left, right) => compareLeadStatus(left.status, right.status))
  }, [objects])

  const outreachTasks = useMemo(() => {
    return (pending?.active ?? []).filter((item) => /outreach|melbourne/i.test(item))
  }, [pending])

  const isLoading = objectsLoading || pendingLoading

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', height: '100%' }}>
      <section>
        <div style={{ marginBottom: '20px' }}>
          <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
            Agency pipeline
          </h1>
          <p style={{ color: '#5c7468', fontSize: '13px', margin: 0 }}>
            Active outreach, contact status, and what still needs to move.
          </p>
        </div>

        {isLoading ? (
          <p style={mutedLoadingStyle}>Loading...</p>
        ) : activeLeads.length === 0 ? (
          <p style={mutedEmptyStyle}>No active leads. Add a file to leads/active/ and run bootstrap.</p>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
            {activeLeads.map((lead) => {
              const badgeStyle = getStatusBadgeStyle(lead.status)

              return (
                <article
                  key={lead.id}
                  className="glass"
                  style={{
                    padding: '22px',
                    borderRadius: '16px',
                    border: '1px solid rgba(139,175,158,0.1)',
                    opacity: lead.status.toLowerCase() === 'dead' ? 0.55 : 1,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px', marginBottom: '18px' }}>
                    <h2 className="font-heading" style={{ fontSize: '24px', lineHeight: 1.1, color: 'var(--kores-light)', margin: 0 }}>
                      {lead.name}
                    </h2>
                    <span
                      className="tag-pill"
                      style={{
                        background: badgeStyle.background,
                        borderColor: badgeStyle.borderColor,
                        color: badgeStyle.color,
                        fontSize: '10px',
                        textTransform: 'uppercase',
                      }}
                    >
                      {lead.status}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gap: '14px' }}>
                    <DetailRow label="Best contact route" value={lead.contactRoute} />
                    <DetailRow label="Date contacted" value={lead.dateContacted} />
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <section className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
          Outreach tasks
        </p>
        {pendingLoading ? (
          <p style={mutedLoadingStyle}>Loading...</p>
        ) : outreachTasks.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {outreachTasks.map((task) => (
              <div
                key={task}
                style={{
                  padding: '14px 16px',
                  borderRadius: '10px',
                  background: 'rgba(255,255,255,0.02)',
                  border: '1px solid rgba(139,175,158,0.08)',
                  color: 'var(--kores-light)',
                  fontSize: '14px',
                  lineHeight: 1.5,
                }}
              >
                {task}
              </div>
            ))}
          </div>
        ) : (
          <p style={mutedEmptyStyle}>No outreach tasks are currently flagged in `pending.json`.</p>
        )}
      </section>
    </div>
  )
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '4px', letterSpacing: '0.1em' }}>
        {label}
      </p>
      <p style={{ fontSize: '14px', color: 'var(--kores-highlight)', margin: 0 }}>
        {value}
      </p>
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

function stringProperty(properties: Record<string, unknown> | undefined, key: string) {
  if (!properties) return ''
  const needle = key.toLowerCase()
  const entry = Object.entries(properties).find(([propertyName]) => propertyName.toLowerCase() === needle)
  return typeof entry?.[1] === 'string' ? entry[1] : ''
}

function isActiveLeadPath(pathValue: string | undefined) {
  if (!pathValue) return false
  const lowered = pathValue.toLowerCase()
  return lowered.includes('\\leads\\active\\') || lowered.includes('/leads/active/')
}

function compareLeadStatus(left: string, right: string) {
  return statusOrder(left) - statusOrder(right) || left.localeCompare(right)
}

function statusOrder(status: string) {
  const normalized = status.trim().toLowerCase()
  switch (normalized) {
    case 'draft':
      return 0
    case 'sent':
      return 1
    case 'replied':
      return 2
    case 'booked call':
      return 3
    case 'dead':
      return 9
    default:
      return 4
  }
}

function getStatusBadgeStyle(status: string) {
  const normalized = status.trim().toLowerCase()
  if (normalized === 'booked call') {
    return {
      background: 'rgba(139,175,158,0.14)',
      borderColor: 'rgba(139,175,158,0.18)',
      color: 'var(--kores-highlight)',
    }
  }
  if (normalized === 'replied') {
    return {
      background: 'rgba(196,145,59,0.12)',
      borderColor: 'rgba(196,145,59,0.18)',
      color: '#F0C98B',
    }
  }
  if (normalized === 'sent') {
    return {
      background: 'rgba(122,148,134,0.14)',
      borderColor: 'rgba(122,148,134,0.18)',
      color: '#A8C0B4',
    }
  }
  if (normalized === 'dead') {
    return {
      background: 'rgba(92,116,104,0.12)',
      borderColor: 'rgba(92,116,104,0.18)',
      color: '#8D9F96',
    }
  }
  return {
    background: 'rgba(255,255,255,0.05)',
    borderColor: 'rgba(139,175,158,0.12)',
    color: 'var(--kores-light)',
  }
}
