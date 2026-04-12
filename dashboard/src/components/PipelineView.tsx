import { useMemo, useState, type CSSProperties, type FormEvent } from 'react'
import { useFetch } from '../hooks/useData'
import { chatWorkspace, useApiStatus, type ChatResult } from '../hooks/useApi'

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
  firmName: string
  partnerName: string
  hook: string
  priorityRank: string
  status: string
  contactRoute: string
  dateContacted: string
}

export function PipelineView() {
  const { data: objects, loading: objectsLoading } = useFetch<LeadObject[]>('/data/objects.json')
  const { data: pending, loading: pendingLoading } = useFetch<PendingData>('/data/pending.json')
  const apiStatus = useApiStatus()

  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [chatResponse, setChatResponse] = useState<ChatResult | null>(null)
  const [chatError, setChatError] = useState<string | null>(null)

  const activeLeads = useMemo<LeadCard[]>(() => {
    const rankedLeads = [...(objects ?? [])]
      .filter((item) => item.entity_type === 'lead')
      .filter((item) => isActiveLeadPath(item.metadata?.source_path))
      .sort((left, right) => compareLeadSourcePath(left.metadata?.source_path, right.metadata?.source_path))
      .map((item, index) => ({
        id: item.id,
        firmName: deriveFirmName(item),
        partnerName: findPropertyValue(item.properties, [
          'decision maker name',
          'decision maker',
          'partner name',
          'contact name',
        ]),
        hook: findPropertyValue(item.properties, [
          'one visible issue',
          'the hook',
          'best angle',
          'pitch angle',
        ]),
        priorityRank: findPropertyValue(item.properties, ['priority rank', 'priority', 'rank']) || String(index + 1),
        status: stringProperty(item.properties, 'status') || 'Draft',
        contactRoute: stringProperty(item.properties, 'best contact route') || 'Not set',
        dateContacted: stringProperty(item.properties, 'date contacted') || 'Not contacted',
      }))
    return rankedLeads.sort((left, right) => compareLeadStatus(left.status, right.status) || comparePriorityRank(left.priorityRank, right.priorityRank))
  }, [objects])

  const outreachTasks = useMemo(() => {
    return (pending?.active ?? []).filter((item) => /outreach|melbourne/i.test(item))
  }, [pending])

  const isLoading = objectsLoading || pendingLoading

  async function handleChatSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = chatInput.trim()
    if (!query) {
      return
    }

    setChatLoading(true)
    setChatError(null)

    try {
      const response = await chatWorkspace(query)
      setChatResponse(response)
    } catch (error) {
      setChatError(error instanceof Error ? error.message : 'Chat failed')
    } finally {
      setChatLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', height: '100%' }}>
      <section>
        <div style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between', gap: '16px', alignItems: 'center' }}>
          <div>
            <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
              Agency pipeline
            </h1>
            <p style={{ color: '#5c7468', fontSize: '13px', margin: 0 }}>
              Active outreach, contact status, and what still needs to move.
            </p>
          </div>
          <ApiStatusBadge connected={apiStatus.connected} label={apiStatus.label} />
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
                    <div style={{ display: 'grid', gap: '6px' }}>
                      <h2 className="font-heading" style={{ fontSize: '24px', lineHeight: 1.1, color: 'var(--kores-light)', margin: 0 }}>
                        {lead.firmName}
                      </h2>
                      <p style={{ color: '#7E9488', fontSize: '13px', margin: 0 }}>
                        {lead.partnerName || 'Partner not captured yet'}
                      </p>
                    </div>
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
                    <DetailRow label="Angle" value={lead.hook || 'Not captured yet'} />
                    <DetailRow label="Best contact route" value={lead.contactRoute} />
                    <DetailRow label="Date contacted" value={lead.dateContacted} />
                    <DetailRow label="Priority rank" value={lead.priorityRank} />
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

      <section className="glass" style={{ padding: '24px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
        <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>
          Ask about a lead or qualification
        </p>
        <form onSubmit={handleChatSubmit} style={{ display: 'grid', gap: '12px' }}>
          <input
            value={chatInput}
            onChange={(event) => setChatInput(event.target.value)}
            placeholder="Ask about a lead or qualification"
            style={chatInputStyle}
          />
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button type="submit" style={secondaryButtonStyle} disabled={chatLoading}>
              Ask
            </button>
          </div>
        </form>
        {chatLoading && <p style={{ ...mutedLoadingStyle, marginTop: '12px' }}>Thinking...</p>}
        {!chatLoading && chatError && <p style={{ ...errorTextStyle, marginTop: '12px' }}>{chatError}</p>}
        {!chatLoading && chatResponse?.response && (
          <div
            style={{
              marginTop: '14px',
              padding: '14px 16px',
              borderRadius: '10px',
              background: 'rgba(255,255,255,0.02)',
              border: '1px solid rgba(139,175,158,0.08)',
            }}
          >
            <p style={{ color: 'var(--kores-highlight)', fontSize: '14px', margin: 0, lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
              {chatResponse.response}
            </p>
          </div>
        )}
        {!apiStatus.connected && !chatResponse && (
          <p style={{ ...mutedLoadingStyle, marginTop: '12px' }}>
            Start the API server to use chat: python kores-knowledge-os/api.py
          </p>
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

const chatInputStyle = {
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
  cursor: 'pointer',
} satisfies CSSProperties

function stringProperty(properties: Record<string, unknown> | undefined, key: string) {
  if (!properties) return ''
  const needle = key.toLowerCase()
  const entry = Object.entries(properties).find(([propertyName]) => propertyName.toLowerCase() === needle)
  return coerceString(entry?.[1])
}

function isActiveLeadPath(pathValue: string | undefined) {
  if (!pathValue) return false
  const lowered = pathValue.toLowerCase()
  return lowered.includes('\\leads\\active\\') || lowered.includes('/leads/active/')
}

function deriveFirmName(item: LeadObject) {
  const sourcePath = item.metadata?.source_path
  const stem = sourcePath
    ?.split(/[/\\]/)
    .pop()
    ?.replace(/^\d{6}-/, '')
    .replace(/\.md$/i, '')

  if (!stem) {
    return item.name || 'Untitled lead'
  }

  return stem
    .replace(/-/g, ' ')
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .trim()
}

function findPropertyValue(properties: Record<string, unknown> | undefined, candidates: string[]) {
  if (!properties) return ''

  const normalizedCandidates = candidates.map(normalizePropertyKey)
  for (const [propertyName, value] of Object.entries(properties)) {
    const normalizedKey = normalizePropertyKey(propertyName)
    if (normalizedCandidates.some((candidate) => normalizedKey.includes(candidate))) {
      return coerceString(value)
    }
  }

  return ''
}

function normalizePropertyKey(value: string) {
  return value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
}

function coerceString(value: unknown) {
  if (typeof value === 'string') return value
  if (typeof value === 'number') return String(value)
  return ''
}

function compareLeadSourcePath(left: string | undefined, right: string | undefined) {
  return (left ?? '').localeCompare(right ?? '')
}

function compareLeadStatus(left: string, right: string) {
  return statusOrder(left) - statusOrder(right) || left.localeCompare(right)
}

function comparePriorityRank(left: string, right: string) {
  const leftNumber = Number.parseInt(left, 10)
  const rightNumber = Number.parseInt(right, 10)

  if (Number.isNaN(leftNumber) || Number.isNaN(rightNumber)) {
    return left.localeCompare(right)
  }

  return leftNumber - rightNumber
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
