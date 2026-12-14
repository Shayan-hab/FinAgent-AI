const API_BASE = import.meta.env.VITE_API_BASE ?? '/api/v1'

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(typeof detail === 'string' ? detail : `Request failed (${status})`)
    this.status = status
    this.detail = detail
  }
}

function getToken(): string | null {
  return localStorage.getItem('fa_access_token')
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem('fa_access_token', access)
  localStorage.setItem('fa_refresh_token', refresh)
}

export function clearTokens() {
  localStorage.removeItem('fa_access_token')
  localStorage.removeItem('fa_refresh_token')
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers)
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    let detail: unknown = res.statusText
    try {
      const body = await res.json()
      detail = body.detail ?? body
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export type User = {
  id: string
  email: string
  full_name: string
  role: string
  is_active: boolean
}

export type TokenResponse = {
  access_token: string
  refresh_token: string
  token_type: string
}

export const authApi = {
  login: (email: string, password: string) =>
    api<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  me: () => api<User>('/auth/me'),
}

export const dashboardApi = {
  summary: () => api<Record<string, unknown>>('/dashboard/summary'),
}

export const transactionsApi = {
  list: (params: { page?: number; channel?: string } = {}) => {
    const q = new URLSearchParams()
    q.set('page', String(params.page ?? 1))
    q.set('page_size', '20')
    if (params.channel) q.set('channel', params.channel)
    return api<{
      items: TransactionRow[]
      total: number
      page: number
      page_size: number
    }>(`/transactions?${q}`)
  },
  get: (id: string) => api<TransactionDetail>(`/transactions/${id}`),
}

export type TransactionRow = {
  id: string
  transaction_reference: string
  customer_id: string
  amount: string
  currency: string
  amount_pkr: string
  transaction_channel: string
  payment_rail: string
  transaction_type: string
  risk_category: string | null
  timestamp: string
  is_synthetic: boolean
}

export type TransactionDetail = TransactionRow & {
  source_ip?: string
  device_fingerprint?: string
  prediction?: Record<string, unknown> | null
}

export const investigationsApi = {
  list: (params: { page?: number; status?: string } = {}) => {
    const q = new URLSearchParams()
    q.set('page', String(params.page ?? 1))
    if (params.status) q.set('status', params.status)
    return api<{ items: InvestigationRow[]; total: number }>(`/investigations?${q}`)
  },
  get: (id: string) => api<InvestigationDetail>(`/investigations/${id}`),
  start: (id: string, mode: 'sync' | 'background' = 'sync') =>
    api<Record<string, unknown>>(`/investigations/${id}/start`, {
      method: 'POST',
      body: JSON.stringify({ mode }),
    }),
  agents: (id: string) =>
    api<{ items: AgentLog[] }>(`/investigations/${id}/agents`),
  evidence: (id: string) =>
    api<{ items: EvidenceRow[] }>(`/investigations/${id}/evidence`),
  resume: (id: string, body: { action: string; comments?: string; edits?: Record<string, unknown> }) =>
    api<Record<string, unknown>>(`/investigations/${id}/resume`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  demoScenarios: () =>
    api<{ items: DemoScenario[] }>('/investigations/demo-scenarios'),
}

export type InvestigationRow = {
  id: string
  investigation_reference: string
  transaction_id: string
  customer_id: string
  initial_risk_score: number
  investigation_status: string
  investigation_risk_level: string | null
  langgraph_thread_id?: string | null
  created_at: string
}

export type InvestigationDetail = InvestigationRow & {
  iteration_count: number
  five_questions: Record<string, string>
  updated_at: string
}

export type AgentLog = {
  agent_name: string
  execution_status: string
  output_summary: Record<string, unknown> | null
  error_message: string | null
  started_at: string
  completed_at: string | null
}

export type EvidenceRow = {
  id: string
  agent_name: string
  evidence_type: string
  evidence_source: string
  evidence_data: Record<string, unknown>
  confidence: number | null
  verification_status: string
  evidence_timestamp: string
}

export type DemoScenario = {
  scenario_id: string
  name: string
  description: string
  channel: string
}

export const reportsApi = {
  list: (params: { page?: number; investigation_id?: string; report_status?: string } = {}) => {
    const q = new URLSearchParams()
    q.set('page', String(params.page ?? 1))
    if (params.investigation_id) q.set('investigation_id', params.investigation_id)
    if (params.report_status) q.set('report_status', params.report_status)
    return api<{ items: StrDraftRow[]; total: number; disclaimer: string }>(`/reports?${q}`)
  },
  get: (id: string) => api<StrDraftDetail>(`/reports/${id}`),
  exportMarkdown: (id: string) =>
    api<{ content: string; disclaimer: string }>(`/reports/${id}/export/str-template`),
  approve: (id: string, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ comments }),
    }),
  reject: (id: string, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify({ comments }),
    }),
  edit: (id: string, edits: Record<string, unknown>, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/edit`, {
      method: 'POST',
      body: JSON.stringify({ edits, comments }),
    }),
  reinvestigate: (id: string, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/request-reinvestigation`, {
      method: 'POST',
      body: JSON.stringify({ comments }),
    }),
  escalate: (id: string, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/escalate`, {
      method: 'POST',
      body: JSON.stringify({ comments }),
    }),
  inconclusive: (id: string, comments?: string) =>
    api<Record<string, unknown>>(`/reports/${id}/inconclusive`, {
      method: 'POST',
      body: JSON.stringify({ comments }),
    }),
}

export type StrDraftRow = {
  id: string
  investigation_id: string
  report_version: number
  template_id: string
  report_status: string
  filing_status: string
  generated_at: string
  approved_at?: string | null
}

export type StrDraftDetail = StrDraftRow & {
  report_content: Record<string, unknown>
  report_markdown: string | null
  approved_by?: string | null
  disclaimer: string
}
