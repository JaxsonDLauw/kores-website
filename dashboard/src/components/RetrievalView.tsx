import { useState } from 'react'
import { useFetch } from '../hooks/useData'
import { Database, Network } from 'lucide-react'

type Entity = {
  entity_name: string
  entity_type: string
  source_path: string
}

export function RetrievalView() {
  const { data: entities } = useFetch<Entity[]>('/data/entities.json')
  const [view, setView] = useState<'graph' | 'list'>('graph')

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
        <div>
          <h1 className="font-heading" style={{ fontSize: '32px', color: 'var(--kores-light)', marginBottom: '4px' }}>
            Retrieval Intelligence
          </h1>
          <p style={{ color: '#5c7468', fontSize: '13px' }}>
            Semantic index of key entities across the Kores corpus.
          </p>
        </div>

        <div style={{ display: 'flex', background: 'rgba(139,175,158,0.05)', padding: '4px', borderRadius: '8px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <button 
            onClick={() => setView('graph')}
            style={{ 
              display: 'flex', alignItems: 'center', gap: '8px', padding: '6px 12px', border: 'none', borderRadius: '6px',
              background: view === 'graph' ? 'rgba(139,175,158,0.1)' : 'transparent',
              color: view === 'graph' ? 'var(--kores-accent)' : '#5c7468',
              cursor: 'pointer', fontSize: '12px', transition: 'all 0.2s'
            }}
          >
            <Network size={14} /> Graph
          </button>
          <button 
            onClick={() => setView('list')}
            style={{ 
              display: 'flex', alignItems: 'center', gap: '8px', padding: '6px 12px', border: 'none', borderRadius: '6px',
              background: view === 'list' ? 'rgba(139,175,158,0.1)' : 'transparent',
              color: view === 'list' ? 'var(--kores-accent)' : '#5c7468',
              cursor: 'pointer', fontSize: '12px', transition: 'all 0.2s'
            }}
          >
            <Database size={14} /> List
          </button>
        </div>
      </header>

      <div style={{ flex: 1, minHeight: 0, position: 'relative' }}>
        {view === 'graph' ? (
          <div style={{ 
            height: '100%', 
            background: 'rgba(0,0,0,0.4)', 
            borderRadius: '12px', 
            border: '1px solid rgba(139,175,158,0.1)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            position: 'relative',
            overflow: 'hidden'
          }}>
            {/* Living Graph Animation */}
            <svg style={{ position: 'absolute', width: '100%', height: '100%', opacity: 0.4 }}>
              <defs>
                <radialGradient id="dot-gradient">
                  <stop offset="0%" stopColor="var(--kores-accent)" stopOpacity="0.8" />
                  <stop offset="100%" stopColor="var(--kores-accent)" stopOpacity="0" />
                </radialGradient>
              </defs>
              {/* Simulated Nodes/Nodes */}
              {[...Array(20)].map((_, i) => (
                <circle 
                  key={i} 
                  cx={`${Math.random() * 100}%`} 
                  cy={`${Math.random() * 100}%`} 
                  r="2" 
                  fill="url(#dot-gradient)"
                >
                  <animate attributeName="opacity" values="0;0.5;0" dur={`${3 + Math.random() * 5}s`} repeatCount="indefinite" begin={`${Math.random() * 5}s`} />
                </circle>
              ))}
              {/* Simulated Connections */}
              {[...Array(10)].map((_, i) => (
                <line 
                  key={i} 
                  x1={`${Math.random() * 100}%`} 
                  y1={`${Math.random() * 100}%`} 
                  x2={`${Math.random() * 100}%`} 
                  y2={`${Math.random() * 100}%`} 
                  stroke="var(--kores-highlight)" 
                  strokeWidth="0.5" 
                  opacity="0.1"
                >
                  <animate attributeName="opacity" values="0;0.1;0" dur={`${5 + Math.random() * 5}s`} repeatCount="indefinite" />
                </line>
              ))}
            </svg>
            
            <div style={{ zIndex: 1, textAlign: 'center', padding: '40px', background: 'rgba(30,30,28,0.8)', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)', backdropFilter: 'blur(8px)' }}>
              <Network size={48} style={{ color: 'var(--kores-accent)', marginBottom: '16px' }} />
              <h3 className="font-heading" style={{ color: 'var(--kores-light)', fontSize: '24px', marginBottom: '8px' }}>Neural Mapping Active</h3>
              <p style={{ color: 'var(--kores-highlight)', fontSize: '14px' }}>Semantic fragments are being dynamically clustered.</p>
              <p style={{ color: '#5c7468', fontSize: '11px', marginTop: '16px', letterSpacing: '0.05em', textTransform: 'uppercase' }}>Rendering {entities?.length || '...'} knowledge entities</p>
            </div>
          </div>
        ) : (
          <div style={{ height: '100%', overflowY: 'auto' }}>
            {!entities ? (
              <div style={{ color: '#5c7468', fontStyle: 'italic', padding: '40px', textAlign: 'center' }}>
                Entity metadata being indexed...
              </div>
            ) : (
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead style={{ position: 'sticky', top: 0, background: 'var(--kores-dark)', zIndex: 2 }}>
                  <tr>
                    <th scope="col" style={{ padding: '12px 16px', fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em', borderBottom: '1px solid rgba(139,175,158,0.2)' }}>Entity</th>
                    <th scope="col" style={{ padding: '12px 16px', fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em', borderBottom: '1px solid rgba(139,175,158,0.2)' }}>Source</th>
                    <th scope="col" style={{ padding: '12px 16px', fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em', borderBottom: '1px solid rgba(139,175,158,0.2)', textAlign: 'right' }}>Type</th>
                  </tr>
                </thead>
                <tbody>
                  {entities.map((entity, i) => (
                    <tr key={i} style={{ borderBottom: '1px solid rgba(139,175,158,0.05)' }}>
                      <td style={{ padding: '16px', fontSize: '13px', color: 'var(--kores-highlight)', maxWidth: '400px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {entity.entity_name}
                      </td>
                      <td style={{ padding: '16px', fontSize: '12px', color: '#5c7468', fontFamily: 'monospace' }}>
                        {entity.source_path}
                      </td>
                      <td style={{ padding: '16px', fontSize: '13px', color: 'var(--kores-accent)', textAlign: 'right', fontWeight: 500 }}>
                        {entity.entity_type}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
