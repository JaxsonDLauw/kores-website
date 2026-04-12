import { useState, useRef, useEffect } from 'react'
import gsap from 'gsap'

import { CommandView } from './components/CommandView'
import { PipelineView } from './components/PipelineView'
import { BuildView } from './components/BuildView'
import { Shell } from './components/Shell'
import type { ViewKey } from './components/Shell'

function App() {
  const [activeView, setActiveView] = useState<ViewKey>('command')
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
    case 'command':
      return <CommandView />
    case 'pipeline':
      return <PipelineView />
    case 'build':
      return <BuildView />
    default:
      return null
  }
}

export default App
