import request from '@/config/axios'

export interface CheckupSystem {
  code: string
  name: string
  domain: string
}

export interface CheckupWarning {
  code: string
  message: string
}

export interface CheckupScope {
  systems: CheckupSystem[]
  table_budget: number
  catalog_version: string
  captured_at: string
}

export interface CheckupProject {
  id: string
  tenant_id: string
  hospital_name: string
  hospital_level: string
  owner: string
  start_date: string
  end_date: string
  status: 'draft' | 'active' | 'archived'
  data_mode: 'database' | 'file' | 'mixed'
  data_mode_label: string
  notes: string
  scope: CheckupScope
  warnings: CheckupWarning[]
  can_activate: boolean
  next_step: string
  created_at: string
  updated_at: string
}

export interface CheckupProjectPage {
  items: CheckupProject[]
  total: number
  stats: Record<string, number>
  limit: number
  offset: number
}

export interface CheckupMeta {
  catalog_version: string
  hospital_levels: string[]
  data_modes: { value: string; label: string }[]
  systems: CheckupSystem[]
  scope_limits: {
    max_systems: number
    min_tables: number
    max_tables: number
    max_days: number
  }
}

export interface CheckupAuditEvent {
  id: number
  action: string
  actor: string
  detail: Record<string, any>
  created_at: string
}

export const getCheckupMeta = () => {
  return request.get<CheckupMeta>({ url: '/checkup/project/meta' })
}

export const getCheckupProjectPage = (params: any) => {
  return request.get<CheckupProjectPage>({ url: '/checkup/project/list', params })
}

export const getCheckupProject = (id: string) => {
  return request.get<CheckupProject>({ url: '/checkup/project/get', params: { id } })
}

export const getCheckupProjectAudit = (id: string) => {
  return request.get<{ items: CheckupAuditEvent[] }>({
    url: '/checkup/project/audit',
    params: { id }
  })
}

export const createCheckupProject = (data: any) => {
  return request.post<CheckupProject>({ url: '/checkup/project/create', data })
}

export const updateCheckupProject = (data: any) => {
  return request.put<CheckupProject>({ url: '/checkup/project/update', data })
}

export const activateCheckupProject = (data: {
  id: string
  acknowledge_warnings: boolean
}) => {
  return request.post<CheckupProject>({ url: '/checkup/project/activate', data })
}

export const archiveCheckupProject = (id: string) => {
  return request.post<CheckupProject>({ url: '/checkup/project/archive', data: { id } })
}
