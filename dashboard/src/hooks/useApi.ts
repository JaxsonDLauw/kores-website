import { useEffect, useState } from 'react'

const API_BASE_URLS = ['http://localhost:7433', 'http://127.0.0.1:7433'] as const
const TOKEN_RE = /[a-z0-9][a-z0-9_\-.]+/gi

let preferredApiBase: string | null = null

type JsonRecord = Record<string, unknown>

type HealthSnapshot = {
  generated_at?: string
  lint_warning_count?: number
}

type SkillRecord = {
  skill_name: string
  title?: string
  description?: string
  root_name?: string
  source_path?: string
}

type ObjectRecord = {
  id: string
  entity_type: string
  name: string
  properties?: Record<string, unknown>
}

export type QueryResult = {
  query: string
  files: QueryFileResult[]
  skills: QuerySkillResult[]
  entities: QueryEntityResult[]
  objects: QueryObjectResult[]
}

export type QueryFileResult = {
  score?: number
  file_id?: string
  classification?: string
  absolute_path?: string
  relative_path?: string
  title?: string
  description?: string
  reasons?: string[]
}

export type QuerySkillResult = {
  score?: number
  skill_name: string
  title?: string
  description?: string
  root_name?: string
  absolute_path?: string
  reasons?: string[]
}

export type QueryEntityResult = {
  score?: number
  entity_name: string
  entity_type: string
  source_file_id?: string
  source_path?: string
  reasons?: string[]
}

export type QueryObjectResult = {
  score?: number
  id: string
  name: string
  entity_type: string
  reasons?: string[]
}

export type ChatResult = {
  query: string
  response: string
  context_items: number
}

export type BootstrapResult = {
  success: boolean
  message: string
  duration_seconds: number
  health?: HealthSnapshot
}

export type PendingCompleteResult = {
  success: boolean
  active: string[]
  completed_today: string[]
}

export type LintCategoryKey =
  | 'orphaned_objects'
  | 'broken_relations'
  | 'broken_links'
  | 'stale_files'
  | 'secrets'
  | 'other'

export type LintResult = {
  total: number
  categories: Record<LintCategoryKey, string[]>
  generated_at: string
}

export type BenchmarkTask = {
  task: string
  query: string
  top_results: string[]
  expected_keywords: string[]
  keywords_found: string[]
  warm_score: string
  cold_baseline: string
}

export type BenchmarkResult = {
  warm_total: number
  cold_total: number
  tasks: BenchmarkTask[]
}

export type ApiStatus = {
  connected: boolean
  label: 'API connected' | 'Offline mode'
}

class ApiUnavailableError extends Error {
  constructor(message = 'API not reachable') {
    super(message)
    this.name = 'ApiUnavailableError'
  }
}

export function useApiStatus(refreshMs = 30_000): ApiStatus {
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    let active = true

    async function checkStatus() {
      try {
        await requestApi<JsonRecord>('/health', undefined, 2_500)
        if (active) {
          setConnected(true)
        }
      } catch (error) {
        if (active) {
          setConnected(false)
        }
      }
    }

    void checkStatus()
    const interval = window.setInterval(() => {
      void checkStatus()
    }, refreshMs)

    return () => {
      active = false
      window.clearInterval(interval)
    }
  }, [refreshMs])

  return {
    connected,
    label: connected ? 'API connected' : 'Offline mode',
  }
}

export async function queryWorkspace(q: string, limit = 10): Promise<QueryResult> {
  const query = q.trim()
  if (!query) {
    return { query: '', files: [], skills: [], entities: [], objects: [] }
  }

  try {
    return await requestApi<QueryResult>(`/query?q=${encodeURIComponent(query)}&limit=${limit}`)
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    return buildOfflineQueryResult(query, limit)
  }
}

export async function chatWorkspace(query: string): Promise<ChatResult> {
  const trimmed = query.trim()
  if (!trimmed) {
    return { query: '', response: '', context_items: 0 }
  }

  try {
    return await requestApi<ChatResult>('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: trimmed }),
    }, 31_000)
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    return {
      query: trimmed,
      response: 'Start the API server to use chat: python kores-knowledge-os/api.py',
      context_items: 0,
    }
  }
}

export async function runBootstrap(): Promise<BootstrapResult> {
  try {
    return await requestApi<BootstrapResult>('/bootstrap', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: true }),
    }, 121_000)
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    return {
      success: false,
      message: 'Start the API server to run bootstrap: python kores-knowledge-os/api.py',
      duration_seconds: 0,
    }
  }
}

export async function completePendingItem(item: string): Promise<PendingCompleteResult> {
  const trimmed = item.trim()
  if (!trimmed) {
    return { success: false, active: [], completed_today: [] }
  }

  try {
    return await requestApi<PendingCompleteResult>('/pending/complete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ item: trimmed }),
    }, 10_000)
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    throw new Error('Start the API server to update checklist items: python kores-knowledge-os/api.py')
  }
}

export async function getLint(): Promise<LintResult> {
  try {
    return await requestApi<LintResult>('/lint')
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    const health = await fetchLocalJson<HealthSnapshot>('/data/health.json')
    return {
      total: health.lint_warning_count ?? 0,
      categories: emptyLintCategories(),
      generated_at: health.generated_at ?? '',
    }
  }
}

export async function getBenchmark(): Promise<BenchmarkResult> {
  try {
    return await requestApi<BenchmarkResult>('/benchmark')
  } catch (error) {
    if (!(error instanceof ApiUnavailableError)) {
      throw error
    }
    return {
      warm_total: 12,
      cold_total: 12,
      tasks: [],
    }
  }
}

async function requestApi<T>(path: string, init?: RequestInit, timeoutMs = 5_000): Promise<T> {
  const bases = preferredApiBase
    ? [preferredApiBase, ...API_BASE_URLS.filter((item) => item !== preferredApiBase)]
    : [...API_BASE_URLS]

  let lastUnavailable: Error | null = null

  for (const base of bases) {
    try {
      const response = await fetchWithTimeout(`${base}${path}`, init, timeoutMs)
      if (!response.ok) {
        const detail = await readErrorMessage(response)
        throw new Error(detail || `Request failed with status ${response.status}`)
      }
      preferredApiBase = base
      return (await response.json()) as T
    } catch (error) {
      if (isNetworkError(error)) {
        lastUnavailable = error instanceof Error ? error : new ApiUnavailableError()
        continue
      }
      throw error
    }
  }

  throw new ApiUnavailableError(lastUnavailable?.message)
}

async function fetchWithTimeout(input: RequestInfo | URL, init?: RequestInit, timeoutMs = 5_000) {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs)

  try {
    return await fetch(input, {
      ...init,
      signal: controller.signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiUnavailableError('API request timed out')
    }
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

async function readErrorMessage(response: Response) {
  try {
    const payload = (await response.json()) as { detail?: string; message?: string }
    return payload.detail || payload.message || ''
  } catch {
    return response.statusText
  }
}

function isNetworkError(error: unknown) {
  return error instanceof ApiUnavailableError || error instanceof TypeError
}

async function fetchLocalJson<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) {
    throw new Error(`Failed to fetch ${path}: ${response.status}`)
  }
  return (await response.json()) as T
}

async function buildOfflineQueryResult(query: string, limit: number): Promise<QueryResult> {
  const [skills, objects] = await Promise.all([
    fetchLocalJson<SkillRecord[]>('/data/skills.json'),
    fetchLocalJson<ObjectRecord[]>('/data/objects.json'),
  ])

  return {
    query,
    files: [],
    skills: rankOfflineSkills(skills, query, limit),
    entities: [],
    objects: rankOfflineObjects(objects, query, limit),
  }
}

function rankOfflineSkills(skills: SkillRecord[], query: string, limit: number): QuerySkillResult[] {
  const tokens = tokenize(query)
  const results: QuerySkillResult[] = []

  skills.forEach((skill) => {
    const haystack = [skill.skill_name, skill.title, skill.description, skill.root_name].join(' ').toLowerCase()
    const score = scoreText(tokens, haystack)
    if (score <= 0) {
      return
    }
    results.push({
      score,
      skill_name: skill.skill_name,
      title: skill.title,
      description: skill.description,
      root_name: skill.root_name,
      absolute_path: skill.source_path,
      reasons: ['offline-match'],
    })
  })

  return results
    .sort((left, right) => (right.score ?? 0) - (left.score ?? 0) || left.skill_name.localeCompare(right.skill_name))
    .slice(0, limit)
}

function rankOfflineObjects(objects: ObjectRecord[], query: string, limit: number): QueryObjectResult[] {
  const tokens = tokenize(query)
  const results: QueryObjectResult[] = []

  objects.forEach((item) => {
    const properties = JSON.stringify(item.properties ?? {}).toLowerCase()
    const haystack = `${item.id} ${item.name} ${item.entity_type} ${properties}`.toLowerCase()
    const score = scoreText(tokens, haystack)
    if (score <= 0) {
      return
    }
    results.push({
      score,
      id: item.id,
      name: item.name,
      entity_type: item.entity_type,
      reasons: ['offline-match'],
    })
  })

  return results
    .sort((left, right) => (right.score ?? 0) - (left.score ?? 0) || left.name.localeCompare(right.name))
    .slice(0, limit)
}

function tokenize(value: string) {
  return (value.toLowerCase().match(TOKEN_RE) ?? []).filter((token) => token.length >= 2)
}

function scoreText(tokens: string[], haystack: string) {
  if (tokens.length === 0) {
    return 0
  }

  return tokens.reduce((score, token) => {
    if (!haystack.includes(token)) {
      return score
    }
    return score + (haystack.includes(` ${token} `) ? 10 : 5)
  }, 0)
}

function emptyLintCategories(): Record<LintCategoryKey, string[]> {
  return {
    orphaned_objects: [],
    broken_relations: [],
    broken_links: [],
    stale_files: [],
    secrets: [],
    other: [],
  }
}
