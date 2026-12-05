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
  affected_count: number
  evidence: Record<string, any>
  impact: string
  recommendation: string
  owner: string
  first_seen: string
  last_seen: string
}

export const getRuleCatalog = () => {
  return request.get<{ version: string; items: any[] }>({ url: '/checkup/scan/catalog' })
}

export const runCheckupScan = (data: { project_id: string; rule_ids?: string[] }) => {
  return request.post<CheckupScan>({ url: '/checkup/scan/run', data })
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
