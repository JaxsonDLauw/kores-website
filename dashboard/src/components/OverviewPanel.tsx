import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { useFetch } from '../hooks/useData'

type ActivityEntry = {
  date: string
  title: string
}

type ActivityData = {
  entries: ActivityEntry[]
}

type HealthData = {
  lint_warning_count: number
  warnings: string[]
  total_files: number
  canonical: number
  skills_count: number
  summaries_count: number
}

type PendingData = {
  active: string[]
  blocked: string[]
}

export function OverviewPanel() {
  const { data: activity } = useFetch<ActivityData>('/data/activity.json')
  const { data: health } = useFetch<HealthData>('/data/health.json')
  const { data: pending } = useFetch<PendingData>('/data/pending.json')

  const count1Ref = useRef<HTMLDivElement>(null)
  const count2Ref = useRef<HTMLDivElement>(null)
  const count3Ref = useRef<HTMLDivElement>(null)
  const count4Ref = useRef<HTMLDivElement>(null)
  const titleRef = useRef<HTMLHeadingElement>(null)
  const subtitleRef = useRef<HTMLParagraphElement>(null)

  useEffect(() => {
    if (!health) return

    const counts = [
      { ref: count1Ref, val: health.skills_count || 1421 },
      { ref: count2Ref, val: health.total_files || 7640 },
      { ref: count3Ref, val: health.canonical || 115 },
      { ref: count4Ref, val: health.summaries_count || 120 }, 
    ]

    const ctx = gsap.context(() => {
      // Hero entrance
      if (titleRef.current && subtitleRef.current) {
        gsap.fromTo([titleRef.current, subtitleRef.current], 
          { opacity: 0, y: 30 },
          { opacity: 1, y: 0, duration: 1.2, stagger: 0.2, ease: 'power3.out' }
        )
      }

      // Metric counts entrance
      counts.forEach(({ ref, val }, index) => {
        if (ref.current) {
          gsap.fromTo(ref.current, 
            { innerText: '0', opacity: 0, y: 20 },
            { 
              innerText: val, 
              opacity: 1,
              y: 0,
              duration: 1.2, 
              delay: index * 0.1, // Stagger
              ease: 'power3.out',
              snap: { innerText: 1 },
              onUpdate: function() {
                if (ref.current) {
                  ref.current.innerText = Math.ceil(Number(ref.current.innerText)).toLocaleString()
                }
              }
            }
          )
        }
      })
    })

    return () => ctx.revert()
  }, [health])

  return (
    <div className="panel-overview" style={{ position: 'relative' }}>
      <div className="hero-orb hero-orb-1"></div>
      <div className="hero-orb hero-orb-2"></div>
      
      <div style={{ position: 'relative', zIndex: 1, marginBottom: '64px', paddingTop: '16px' }}>
        <h1 ref={titleRef} className="font-heading" style={{ fontSize: '72px', margin: 0, color: 'var(--kores-light)', lineHeight: 1 }}>
          Kores OS
        </h1>
        <p ref={subtitleRef} style={{ fontSize: '20px', color: 'var(--kores-accent)', marginTop: '8px' }}>
          Growth, built with care.
        </p>
      </div>

      <section className="metrics-grid" style={{ 
        position: 'relative',
        zIndex: 1,
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', 
        width: '100%', 
        marginBottom: '60px',
        gap: '1px',
        background: 'var(--color-border)',
        border: '1px solid var(--color-border)',
        borderRadius: 'var(--radius-lg)',
        overflow: 'hidden'
      }}>
        {[
          { ref: count1Ref, label: 'Skills Catalogued', val: '1,421' },
          { ref: count2Ref, label: 'Files Indexed', val: '7,851' },
          { ref: count3Ref, label: 'Canonical Documents', val: '113' },
          { ref: count4Ref, label: 'Summaries Generated', val: '90' },
        ].map((stat, i) => (
          <div key={i} style={{ background: 'var(--kores-dark)', padding: '32px 24px' }}>
            <div 
              className="font-heading" 
              style={{ fontSize: '64px', color: 'var(--kores-light)', lineHeight: '1', marginBottom: '8px' }} 
              ref={stat.ref}
            >
              {stat.val}
            </div>
            <div style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--kores-highlight)', letterSpacing: '0.1em', fontWeight: 600 }}>
              {stat.label}
            </div>
          </div>
        ))}
      </section>

      <div style={{ fontSize: '16px', fontStyle: 'italic', color: 'var(--kores-highlight)', marginBottom: '80px' }}>
        "The complete intelligence layer for Kores — queryable by any agent, any session, from cold start."
      </div>

      <div style={{ marginBottom: '80px' }}>
        <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '16px', letterSpacing: '0.1em' }}>Recent Activity</p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {activity?.entries.slice(0, 3).map((entry, i) => (
            <div key={i} style={{ display: 'flex', gap: '16px', fontSize: '13px' }}>
              <span style={{ color: '#5c7468', minWidth: '80px' }}>{entry.date}</span>
              <span style={{ color: 'var(--kores-light)' }}>{entry.title}</span>
            </div>
          ))}
        </div>
      </div>

      <div style={{ display: 'flex', gap: '80px' }}>
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '16px', letterSpacing: '0.1em' }}>Most Recent Lint Warning</p>
          <div style={{ fontSize: '14px', color: 'var(--kores-highlight)', lineHeight: '1.5' }}>
            {health?.warnings?.[0] || (health?.lint_warning_count ? "System contains 1 active warning regarding catalog integrity." : "No active lint warnings detected. Catalog is in a healthy state.")}
          </div>
        </div>
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: '11px', textTransform: 'uppercase', color: '#5c7468', marginBottom: '16px', letterSpacing: '0.1em' }}>Pending</p>
          <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {pending?.active.slice(0, 3).map((item: string, i: number) => (
              <li key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: '12px', fontSize: '13px', color: 'var(--kores-light)' }}>
                <div style={{ width: '4px', height: '4px', borderRadius: '50%', backgroundColor: 'var(--kores-accent)', marginTop: '8px', flexShrink: 0 }} />
                {item}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}
