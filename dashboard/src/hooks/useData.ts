import { useEffect, useState } from 'react'

type UseFetchState<T> = {
  data: T | null
  loading: boolean
  error: string | null
}

export function useFetch<T>(path: string): UseFetchState<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let isActive = true

    async function load() {
      setLoading(true)
      setError(null)

      try {
        const response = await fetch(path)
        if (!response.ok) {
          throw new Error(`Failed to fetch ${path}: ${response.status}`)
        }

        const payload = (await response.json()) as T
        if (isActive) {
          setData(payload)
        }
      } catch (err) {
        if (isActive) {
          setError(err instanceof Error ? err.message : 'Unknown fetch error')
        }
      } finally {
        if (isActive) {
          setLoading(false)
        }
      }
    }

    void load()

    return () => {
      isActive = false
    }
  }, [path])

  return { data, loading, error }
}
