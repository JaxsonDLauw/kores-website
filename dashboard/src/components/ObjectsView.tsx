import { useMemo, useState } from 'react'
import { useFetch } from '../hooks/useData'

type RawObject = {
  id?: string
  name?: string
  entity_name?: string
  entity_type?: string
  confidence?: number
  properties?: Record<string, unknown>
  relations?: Record<string, string[] | string | undefined>
  metadata?: {
    confidence?: number
  }
}

type RelationshipRecord = {
  from_id: string
  to_id: string
  relation_type: string
  confidence?: number
}

type NormalizedObject = {
  id: string
  sourceId?: string
  name: string
  entityType: string
  confidence: number
  properties: Record<string, unknown>
  propertyText: string
}

type RelationGroup = {
  label: string
  targets: string[]
}

const ENTITY_TYPE_FILTERS = ['All', 'concept', 'decision', 'tool', 'client', 'lead', 'config', 'skill', 'person'] as const

export function ObjectsView() {
  const {
    data: liveObjects,
    loading: liveObjectsLoading,
  } = useFetch<RawObject[]>('/data/objects.json')
  const {
    data: demoObjects,
    loading: demoObjectsLoading,
  } = useFetch<RawObject[]>('/demo/objects.json')
  const {
    data: liveRelationships,
    loading: liveRelationshipsLoading,
  } = useFetch<RelationshipRecord[]>('/data/relationships.json')
  const {
    data: demoRelationships,
    loading: demoRelationshipsLoading,
  } = useFetch<RelationshipRecord[]>('/demo/relationships.json')

  const [search, setSearch] = useState('')
  const [activeType, setActiveType] = useState<(typeof ENTITY_TYPE_FILTERS)[number]>('All')

  const rawObjects = liveObjects && liveObjects.length > 0 ? liveObjects : demoObjects ?? []
  const relationships =
    liveRelationships && liveRelationships.length > 0
      ? liveRelationships
      : demoRelationships ?? []

  const objects = useMemo<NormalizedObject[]>(() => {
    return rawObjects.map((item, index) => {
      const name = item.name || item.entity_name || 'Untitled object'
      const entityType = item.entity_type || 'unknown'
      const sourceId = item.id
      return {
        id: sourceId || `${entityType}-${name}-${index}`,
        sourceId,
        name,
        entityType,
        confidence: item.metadata?.confidence ?? item.confidence ?? 0,
        properties: item.properties ?? {},
        propertyText: flattenValue(item.properties ?? {}),
      }
    })
  }, [rawObjects])

  const namesById = useMemo(() => {
    const lookup = new Map<string, string>()
    rawObjects.forEach((item) => {
      if (!item.id) return
      lookup.set(item.id, item.name || item.entity_name || item.id)
    })
    return lookup
  }, [rawObjects])

  const relationsByObjectId = useMemo(() => {
    const grouped = new Map<string, RelationGroup[]>()

    rawObjects.forEach((item) => {
      if (!item.id || !item.relations) return
      const relationGroups = normalizeInlineRelations(item.relations, namesById)
      if (relationGroups.length > 0) {
        grouped.set(item.id, relationGroups)
      }
    })

    relationships.forEach((relation) => {
      const sourceId = relation.from_id
      if (!sourceId) return
      const label = formatRelationLabel(relation.relation_type)
      const targetLabel = namesById.get(relation.to_id) || relation.to_id
      const current = grouped.get(sourceId) ?? []
      const existing = current.find((item) => item.label === label)
      if (existing) {
        if (!existing.targets.includes(targetLabel)) {
          existing.targets.push(targetLabel)
        }
      } else {
        current.push({ label, targets: [targetLabel] })
      }
      grouped.set(sourceId, current)
    })

    return grouped
  }, [namesById, rawObjects, relationships])

  const filteredObjects = useMemo(() => {
    const loweredSearch = search.trim().toLowerCase()

    return objects
      .filter((item) => {
        const matchesType = activeType === 'All' || item.entityType === activeType
        const matchesSearch =
          loweredSearch.length === 0 ||
          item.name.toLowerCase().includes(loweredSearch) ||
          item.propertyText.toLowerCase().includes(loweredSearch)

        return matchesType && matchesSearch
      })
      .sort((left, right) => {
        if (right.confidence !== left.confidence) {
          return right.confidence - left.confidence
        }
        return left.name.localeCompare(right.name)
      })
  }, [activeType, objects, search])

  const isLoading =
    liveObjectsLoading || demoObjectsLoading || liveRelationshipsLoading || demoRelationshipsLoading

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <header style={{ marginBottom: '24px' }}>
        <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
          Typed Objects
        </h1>
        <p style={{ color: '#5c7468', fontSize: '13px' }}>
          Browse the object layer by type, confidence, properties, and mapped relationships.
        </p>
      </header>

      <div style={{ marginBottom: '20px' }}>
        <input
          type="text"
          placeholder="Search object names and properties..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          style={{
            width: '100%',
            background: 'rgba(139,175,158,0.05)',
            border: '1px solid rgba(139,175,158,0.1)',
            borderRadius: 'var(--radius-lg)',
            padding: '16px 20px',
            color: 'var(--kores-light)',
            fontSize: '16px',
            fontFamily: 'var(--font-body)',
            transition: 'all 0.3s cubic-bezier(0.2, 0, 0, 1)',
            boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.1)',
          }}
          onFocus={(event) => {
            event.currentTarget.style.borderColor = 'var(--kores-accent)'
            event.currentTarget.style.background = 'rgba(139,175,158,0.08)'
            event.currentTarget.style.boxShadow = '0 0 0 4px rgba(196, 145, 59, 0.1), inset 0 2px 4px rgba(0,0,0,0.1)'
          }}
          onBlur={(event) => {
            event.currentTarget.style.borderColor = 'rgba(139,175,158,0.1)'
            event.currentTarget.style.background = 'rgba(139,175,158,0.05)'
            event.currentTarget.style.boxShadow = 'inset 0 2px 4px rgba(0,0,0,0.1)'
          }}
        />
      </div>

      <div
        className="glass"
        style={{
          display: 'flex',
          gap: '8px',
          flexWrap: 'wrap',
          padding: '12px',
          borderRadius: '16px',
          marginBottom: '24px',
        }}
      >
        {ENTITY_TYPE_FILTERS.map((entityType) => {
          const isActive = activeType === entityType
          return (
            <button
              key={entityType}
              onClick={() => setActiveType(entityType)}
              style={{
                padding: '8px 14px',
                borderRadius: '999px',
                border: isActive ? '1px solid var(--kores-accent)' : '1px solid rgba(139,175,158,0.1)',
                background: isActive ? 'var(--kores-accent)' : 'rgba(139,175,158,0.05)',
                color: isActive ? 'var(--kores-dark)' : 'var(--kores-highlight)',
                cursor: 'pointer',
                fontSize: '12px',
                fontWeight: isActive ? 600 : 500,
                textTransform: 'capitalize',
                transition: 'all 0.2s ease',
              }}
            >
              {entityType}
            </button>
          )
        })}
      </div>

      <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', paddingRight: '8px' }}>
        {isLoading && filteredObjects.length === 0 ? (
          <div style={{ color: '#5c7468', fontStyle: 'italic', padding: '40px', textAlign: 'center' }}>
            Typed object catalog loading...
          </div>
        ) : filteredObjects.length === 0 ? (
          <div
            className="glass"
            style={{
              padding: '40px',
              borderRadius: '16px',
              border: '1px solid rgba(139,175,158,0.1)',
              textAlign: 'center',
            }}
          >
            <p className="font-heading" style={{ color: 'var(--kores-light)', fontSize: '24px', marginBottom: '8px' }}>
              No objects matched
            </p>
            <p style={{ color: '#5c7468', fontSize: '14px', margin: 0 }}>
              Try a different entity type or broaden the search across object properties.
            </p>
          </div>
        ) : (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
              gap: '16px',
              paddingBottom: '24px',
            }}
          >
            {filteredObjects.map((item) => {
              const relationGroups = item.sourceId ? relationsByObjectId.get(item.sourceId) ?? [] : []
              const propertyPreview = truncateText(item.propertyText, 180)

              return (
                <article
                  key={item.id}
                  className="glass"
                  style={{
                    padding: '24px',
                    borderRadius: '16px',
                    border: '1px solid rgba(139,175,158,0.1)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '18px',
                    minHeight: '240px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '16px' }}>
                    <div style={{ minWidth: 0 }}>
                      <span
                        className="tag-pill"
                        style={{
                          textTransform: 'capitalize',
                          fontSize: '10px',
                          marginBottom: '12px',
                          display: 'inline-flex',
                        }}
                      >
                        {item.entityType}
                      </span>
                      <h2
                        className="font-heading"
                        style={{
                          fontSize: '24px',
                          lineHeight: 1.1,
                          color: 'var(--kores-light)',
                          margin: 0,
                          wordBreak: 'break-word',
                        }}
                      >
                        {item.name}
                      </h2>
                    </div>

                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                      <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', margin: '0 0 6px', letterSpacing: '0.1em' }}>
                        Confidence
                      </p>
                      <p style={{ fontSize: '20px', color: 'var(--kores-accent)', margin: 0, fontFamily: 'monospace', fontWeight: 600 }}>
                        {Math.round(item.confidence * 100)}%
                      </p>
                    </div>
                  </div>

                  <div>
                    <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '8px', letterSpacing: '0.1em' }}>
                      Properties
                    </p>
                    <p style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--kores-highlight)', margin: 0 }}>
                      {propertyPreview || 'No searchable properties.'}
                    </p>
                  </div>

                  <div>
                    <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '10px', letterSpacing: '0.1em' }}>
                      Relations
                    </p>
                    {relationGroups.length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {relationGroups.map((group) => (
                          <div key={`${item.id}-${group.label}`} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                            <span style={{ color: 'var(--kores-accent)', fontSize: '12px', fontWeight: 600 }}>
                              {group.label}
                            </span>
                            <span style={{ color: 'var(--kores-highlight)', fontSize: '13px', lineHeight: 1.5 }}>
                              {group.targets.join(', ')}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p style={{ color: '#5c7468', fontSize: '13px', margin: 0 }}>
                        No mapped relations.
                      </p>
                    )}
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

function normalizeInlineRelations(
  relations: Record<string, string[] | string | undefined>,
  namesById: Map<string, string>,
): RelationGroup[] {
  const groups: RelationGroup[] = []

  Object.entries(relations).forEach(([label, rawValue]) => {
    const values = Array.isArray(rawValue) ? rawValue : rawValue ? [rawValue] : []
    if (values.length === 0) return

    groups.push({
      label: formatRelationLabel(label),
      targets: values.map((value) => namesById.get(value) || value),
    })
  })

  return groups
}

function formatRelationLabel(value: string) {
  return value.replace(/_/g, ' ')
}

function flattenValue(value: unknown): string {
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return value.map(flattenValue).filter(Boolean).join(' ')
  if (value && typeof value === 'object') {
    return Object.values(value)
      .map(flattenValue)
      .filter(Boolean)
      .join(' ')
  }
  return ''
}

function truncateText(value: string, limit: number): string {
  const compact = value.trim()
  if (compact.length <= limit) return compact
  return compact.slice(0, limit).trimEnd() + '...'
}
