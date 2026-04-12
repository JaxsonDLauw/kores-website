import { useState, useRef, useEffect } from 'react'
import gsap from 'gsap'

import { OverviewPanel } from './components/OverviewPanel'
import { CanonicalBrowser } from './components/CanonicalBrowser'
import { ObjectsView } from './components/ObjectsView'
import { SkillsBrowser } from './components/SkillsBrowser'
import { RetrievalView } from './components/RetrievalView'
import { ActivityFeed } from './components/ActivityFeed'
import { StatusPanel } from './components/StatusPanel'
import { Shell } from './components/Shell'
import type { ViewKey } from './components/Shell'

function App() {
  const [activeView, setActiveView] = useState<ViewKey>('overview')
  const contentRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (contentRef.current) {
      // Small entrance fade for panel switching
      gsap.fromTo(contentRef.current,
        { opacity: 0, y: 5 },
        { opacity: 1, y: 0, duration: 0.4, ease: 'power2.out' }
      )
    }
  }, [activeView])

  return (
    <Shell activeView={activeView} onViewChange={setActiveView}>
      <div ref={contentRef} style={{ height: '100%' }}>
        <ViewRenderer activeView={activeView} />
      </div>
    </Shell>
  )
}

function ViewRenderer({ activeView }: { activeView: ViewKey }) {
  switch (activeView) {
    case 'overview':
      return <OverviewPanel />
    case 'canonical':
      return <CanonicalBrowser />
    case 'objects':
      return <ObjectsView />
    case 'skills':
      return <SkillsBrowser />
    case 'retrieval':
      return <RetrievalView />
    case 'activity':
      return <ActivityFeed />
    case 'status':
      return <StatusPanel />
    default:
      return null
  }
}

export default App
