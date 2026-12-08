import request from '@/config/axios'

export interface CheckupReportSummary {
  score: number
  grade: string
  findings: number
  by_severity: Record<string, number>
  by_status: Record<string, number>
  assets: number
  fields: number
  rows: number
  systems: number
  rules: number
  rule_results: number
  duration_ms: number
}

export interface CheckupReport {
  id: string
  project_id: string
  scan_id: string
  rule_catalog_version: string
  status: 'generating' | 'completed' | 'failed'
  summary: CheckupReportSummary
  error: string
  generated_at?: string
  created_at: string
}

export interface CheckupDelivery {
  id: string
  report_id: string
  token: string
  status: 'pending' | 'confirmed'
  customer_name: string
  customer_title: string
  note: string
  confirmed_at?: string
  read_only_url: string
  created_at: string
}

export const generateCheckupReport = (data: { project_id: string; scan_id?: string }) => {
  return request.post<CheckupReport>({ url: '/checkup/report/generate', data })
}

export const retryCheckupReport = (projectId: string, reportId: string) => {
  return request.post<CheckupReport>({
    url: '/checkup/report/retry',
    data: { project_id: projectId, report_id: reportId }
  })
}

export const getCheckupReportList = (params: { projectId: string; limit?: number }) => {
  return request.get<{ items: CheckupReport[]; total: number }>({
    url: '/checkup/report/list',
    params
  })
}

export const getCheckupReport = (projectId: string, id: string) => {
  return request.get<CheckupReport>({
    url: '/checkup/report/get',
    params: { projectId, id }
  })
}

export const getCheckupReportHtml = (projectId: string, id: string) => {
  return request.get<string>({
    url: '/checkup/report/html',
    params: { projectId, id }
  })
}

export const downloadCheckupReportPdf = (projectId: string, id: string) => {
  return request.download<any>({
    url: '/checkup/report/pdf',
    params: { projectId, id }
  })
}

export const createCheckupDelivery = (projectId: string, reportId: string) => {
  return request.post<CheckupDelivery>({
    url: '/checkup/report/delivery',
    data: { project_id: projectId, report_id: reportId }
  })
}

export const getCheckupDelivery = (projectId: string, reportId: string) => {
  return request.get<CheckupDelivery>({
    url: '/checkup/report/delivery',
    params: { projectId, reportId }
  })
}

export const confirmCheckupDelivery = (data: {
  token: string
  customer_name: string
  customer_title?: string
  note?: string
}) => {
  return request.post<any>({ url: '/checkup/report/delivery/confirm', data })
}
