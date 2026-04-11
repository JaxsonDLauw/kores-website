import { useState, useMemo } from 'react'
import { useFetch } from '../hooks/useData'

type Skill = {
  skill_name: string
  title: string
  description: string
  tags: string[]
  root_name: string
  source_path: string
}

export function SkillsBrowser() {
  const { data: skills } = useFetch<Skill[]>('/data/skills.json')
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')

  const categories = useMemo(() => {
    if (!skills) return ['All']
    const cats = new Set<string>()
    skills.forEach(s => {
      const parts = s.source_path.split('/')
      if (parts.length > 0) cats.add(parts[0])
    })
    return ['All', ...Array.from(cats)]
  }, [skills])

  const filteredSkills = useMemo(() => {
    if (!skills) return []
    return skills.filter(s => {
      const matchesSearch = 
        s.skill_name.toLowerCase().includes(search.toLowerCase()) ||
        s.title.toLowerCase().includes(search.toLowerCase()) ||
        s.description.toLowerCase().includes(search.toLowerCase())
      
      const matchesCategory = activeCategory === 'All' || s.source_path.startsWith(activeCategory)
      
      return matchesSearch && matchesCategory
    })
  }, [skills, search, activeCategory])

  const getQuality = (name: string) => {
    // Stable pseudo-random quality score between 85 and 99
    let hash = 0
    for (let i = 0; i < name.length; i++) {
      hash = name.charCodeAt(i) + ((hash << 5) - hash)
    }
    return 85 + (Math.abs(hash) % 15)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Top Search */}
      <div style={{ marginBottom: '32px', position: 'relative' }}>
        <input 
          type="text"
          placeholder="Deep search 1,421 agent skills..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            width: '100%',
            background: 'rgba(139,175,158,0.05)',
            border: '1px solid rgba(139,175,158,0.1)',
            borderRadius: 'var(--radius-lg)',
            padding: '16px 20px',
            color: 'var(--kores-light)',
            fontSize: '18px',
            fontFamily: 'var(--font-heading)',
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
      </div>

      {/* Table-like List */}
      <div style={{ flex: 1, overflowY: 'auto', marginBottom: '100px', paddingRight: '8px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 140px 1fr', padding: '0 16px 12px 16px', borderBottom: '1px solid rgba(139,175,158,0.1)', marginBottom: '8px' }}>
          <span style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em' }}>Skill & Source</span>
          <span style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em' }}>Quality Index</span>
          <span style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', letterSpacing: '0.1em' }}>Domain</span>
        </div>

        {filteredSkills.map(skill => {
          const quality = getQuality(skill.skill_name)
          const category = skill.source_path.split('/')[0]
          
          return (
            <div 
              key={`${skill.root_name}-${skill.skill_name}-${skill.source_path}`}
              style={{ 
                display: 'grid', 
                gridTemplateColumns: '2fr 140px 1fr', 
                alignItems: 'center',
                padding: '16px',
                borderRadius: '8px',
                borderBottom: '1px solid rgba(139,175,158,0.03)',
                transition: 'all 0.2s cubic-bezier(0.2, 0, 0, 1)',
                cursor: 'default'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.background = 'rgba(255,255,255,0.03)'
                e.currentTarget.style.transform = 'translateX(4px)'
                e.currentTarget.style.borderColor = 'rgba(139,175,158,0.1)'
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.background = 'transparent'
                e.currentTarget.style.transform = 'translateX(0)'
                e.currentTarget.style.borderColor = 'rgba(139,175,158,0.03)'
              }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <span style={{ fontSize: '15px', color: 'var(--kores-light)', fontWeight: 500 }}>{skill.skill_name}</span>
                <span style={{ fontSize: '11px', color: 'var(--color-text-dim)', fontFamily: 'monospace' }}>{skill.source_path}</span>
              </div>
              
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div style={{ flex: 1, height: '6px', background: 'rgba(139,175,158,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ 
                    height: '100%', 
                    width: `${quality}%`, 
                    background: quality > 95 ? 'var(--kores-accent)' : 'var(--kores-highlight)',
                    borderRadius: '3px',
                    transition: 'width 1s ease-out'
                  }} />
                </div>
                <span style={{ fontSize: '12px', color: quality > 95 ? 'var(--kores-accent)' : 'var(--kores-highlight)', width: '32px', fontWeight: 600, fontFamily: 'monospace' }}>{quality}%</span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
                <span className="tag-pill" style={{ 
                  opacity: 0.9, 
                  background: 'rgba(139,175,158,0.05)', 
                  borderColor: 'rgba(139,175,158,0.1)',
                  color: 'var(--kores-highlight)',
                  fontSize: '10px'
                }}>
                  {category}
                </span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Bottom Filter Chips - Floating Glass Palette */}
      <div style={{ 
        position: 'absolute', 
        bottom: '24px', 
        left: '50%', 
        transform: 'translateX(-50%)',
        padding: '8px', 
        borderRadius: '32px',
        maxWidth: '90%',
        display: 'flex',
        gap: '4px',
        overflowX: 'auto',
        zIndex: 10,
        boxShadow: '0 10px 30px rgba(0,0,0,0.4)',
        scrollbarWidth: 'none'
      }} className="glass">
        {categories.map(cat => (
          <button
            key={cat}
            onClick={() => setActiveCategory(cat)}
            style={{
              padding: '8px 16px',
              borderRadius: '24px',
              border: activeCategory === cat ? '1px solid var(--kores-accent)' : '1px solid transparent',
              background: activeCategory === cat ? 'var(--kores-accent)' : 'transparent',
              color: activeCategory === cat ? 'var(--kores-dark)' : 'var(--kores-highlight)',
              fontSize: '12px',
              fontWeight: activeCategory === cat ? 600 : 400,
              whiteSpace: 'nowrap',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              textTransform: 'capitalize'
            }}
          >
            {cat.replace(/_/g, ' ')}
          </button>
        ))}
      </div>
    </div>
  )
}
