import request from '@/config/axios'

export interface CheckupScan {
  id: string
  project_id: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'partial'
  rule_catalog_version: string
  started_at?: string
  finished_at?: string
  stats: Record<string, any>
  errors: Record<string, any>
  created_at: string
}

export interface CheckupFinding {
  id: string
  project_id: string
  scan_id: string
  rule_id: string
  rule_name: string
  dimension: string
  asset_id: string
  asset_name: string
  technical_name: string
  field_names: string[]
  severity: 'high' | 'medium' | 'low'
  status: string
  status_label: string
  affected_count: number
  evidence: Record<string, any>
  impact: string
  recommendation: string
  owner: string
  due_date: string
  source_system: string
  first_seen: string
  last_seen: string
}

export interface CheckupFindingEvent {
  id: string
  action: string
  from_status: string
  from_status_label: string
  to_status: string
  to_status_label: string
  owner: string
  due_date: string
  note: string
  actor: string
  created_at: string
}

export const getRuleCatalog = () => {
  return request.get<{ version: string; items: any[] }>({ url: '/checkup/scan/catalog' })
}

export const runCheckupScan = (data: { project_id: string; rule_ids?: string[] }) => {
  return request.post<CheckupScan>({ url: '/checkup/scan/run', data })
}

export const retryCheckupScan = (projectId: string, id: string) => {
  return request.post<CheckupScan>({
    url: '/checkup/scan/retry',
    data: { project_id: projectId, id }
  })
}

export const getCheckupScanList = (params: any) => {
  return request.get<{ items: CheckupScan[]; total: number }>({
    url: '/checkup/scan/list',
    params
  })
}

export const getCheckupScan = (projectId: string, id: string) => {
  return request.get<CheckupScan>({ url: '/checkup/scan/get', params: { projectId, id } })
}

export const getCheckupScanRuns = (projectId: string, id: string) => {
  return request.get<{ items: any[] }>({ url: '/checkup/scan/runs', params: { projectId, id } })
}

export const getCheckupFindingList = (params: any) => {
  return request.get<{ items: CheckupFinding[]; total: number; stats: Record<string, number> }>({
    url: '/checkup/scan/finding/list',
    params
  })
}

export const getCheckupFinding = (projectId: string, id: string) => {
  return request.get<CheckupFinding>({
    url: '/checkup/scan/finding/get',
    params: { projectId, id }
  })
}

export const updateCheckupFinding = (
  projectId: string,
  id: string,
  data: {
    status?: string
    owner?: string
    due_date?: string
    false_positive_reason?: string
    note?: string
  }
) => {
  return request.put<CheckupFinding>({
    url: '/checkup/scan/finding/update',
    data: { project_id: projectId, id, ...data }
  })
}

export const getCheckupFindingEvents = (projectId: string, id: string) => {
  return request.get<{ items: CheckupFindingEvent[] }>({
    url: '/checkup/scan/finding/events',
    params: { projectId, id }
  })
}
