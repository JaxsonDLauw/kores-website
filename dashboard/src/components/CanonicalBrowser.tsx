import { useState, useMemo } from 'react'
import { useFetch } from '../hooks/useData'

type CanonicalFile = {
  file_id: string
  relative_path: string
  basename: string
  tags: string[]
  modified_at: string
  title: string
  description: string
}

export function CanonicalBrowser() {
  const { data: files } = useFetch<CanonicalFile[]>('/data/canonical.json')
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const filteredFiles = useMemo(() => {
    if (!files) return []
    return files.filter(f => 
      f.basename.toLowerCase().includes(search.toLowerCase()) ||
      f.relative_path.toLowerCase().includes(search.toLowerCase())
    )
  }, [files, search])

  const selectedFile = useMemo(() => {
    return files?.find(f => f.file_id === selectedId) || files?.[0]
  }, [files, selectedId])

  return (
    <div style={{ display: 'flex', height: '100%', gap: '40px' }}>
      {/* List Pane */}
      <div style={{ flex: '0 0 65%', display: 'flex', flexDirection: 'column' }}>
        <input 
          type="text"
          placeholder="Search canonical files..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            width: '100%',
            background: 'rgba(139,175,158,0.05)',
            border: '1px solid rgba(139,175,158,0.1)',
            borderRadius: 'var(--radius-lg)',
            padding: '16px 20px',
            color: 'var(--kores-light)',
            fontSize: '16px',
            fontFamily: 'var(--font-body)',
            marginBottom: '24px',
            transition: 'all 0.3s cubic-bezier(0.2, 0, 0, 1)',
            boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.1)'
          }}
          onFocus={(e) => {
            e.currentTarget.style.borderColor = 'var(--kores-accent)'
            e.currentTarget.style.background = 'rgba(139,175,158,0.08)'
            e.currentTarget.style.boxShadow = '0 0 0 4px rgba(196, 145, 59, 0.1), inset 0 2px 4px rgba(0,0,0,0.1)'
          }}
          onBlur={(e) => {
            e.currentTarget.style.borderColor = 'rgba(139,175,158,0.1)'
            e.currentTarget.style.background = 'rgba(139,175,158,0.05)'
            e.currentTarget.style.boxShadow = 'inset 0 2px 4px rgba(0,0,0,0.1)'
          }}
        />

        <div style={{ flex: 1, overflowY: 'auto', paddingRight: '12px' }}>
          {filteredFiles.map((file) => (
            <div 
              key={file.file_id}
              onClick={() => setSelectedId(file.file_id)}
              className="canonical-row"
              style={{
                height: '48px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0 8px',
                cursor: 'pointer',
                borderLeft: selectedId === file.file_id ? '2px solid var(--kores-accent)' : '2px solid transparent',
                background: selectedId === file.file_id ? 'rgba(196,145,59,0.05)' : 'transparent',
                transition: 'all 0.15s ease'
              }}
              onMouseEnter={(e) => {
                if (selectedId !== file.file_id) {
                  e.currentTarget.style.borderLeftColor = 'rgba(196,145,59,0.3)'
                }
              }}
              onMouseLeave={(e) => {
                if (selectedId !== file.file_id) {
                  e.currentTarget.style.borderLeftColor = 'transparent'
                }
              }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                <span style={{ fontSize: '14px', fontWeight: 500, color: 'var(--kores-light)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {file.basename}
                </span>
                <span style={{ fontSize: '11px', color: '#5c7468', fontFamily: 'monospace', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {file.relative_path}
                </span>
              </div>
              <div style={{ display: 'flex', gap: '4px', flexShrink: 0 }}>
                {file.tags.map(tag => (
                  <span key={tag} className="tag-pill">{tag}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Detail Pane */}
      {selectedFile && (
        <div className="glass" style={{ flex: 1, position: 'sticky', top: 0, padding: '32px', borderRadius: '16px', border: '1px solid rgba(139,175,158,0.1)' }}>
          <h2 className="font-heading" style={{ fontSize: '24px', marginBottom: '8px', color: 'var(--kores-light)' }}>
            {selectedFile.basename}
          </h2>
          <div style={{ fontSize: '12px', color: '#5c7468', marginBottom: '16px', wordBreak: 'break-all' }}>
            {selectedFile.relative_path}
          </div>
          
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '24px' }}>
            {selectedFile.tags.map(tag => (
              <span key={tag} className="tag-pill" style={{ fontSize: '11px', padding: '4px 10px' }}>{tag}</span>
            ))}
          </div>

          <div style={{ marginBottom: '32px' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '8px', letterSpacing: '0.1em' }}>Modified</p>
            <p style={{ fontSize: '13px', color: 'var(--kores-highlight)' }}>
              {new Date(selectedFile.modified_at).toLocaleDateString('en-AU', {
                day: '2-digit',
                month: 'short',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
              })}
            </p>
          </div>

          <div>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '12px', letterSpacing: '0.1em' }}>Summary</p>
            <div style={{ fontSize: '14px', color: 'var(--kores-highlight)', lineHeight: '1.6', whiteSpace: 'pre-wrap' }}>
              {selectedFile.description || 'No summary generated.'}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
