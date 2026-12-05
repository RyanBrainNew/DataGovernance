import request from '@/config/axios'

export interface CheckupSource {
  id: string
  project_id: string
  name: string
  system: string
  source_type: 'file' | 'directory' | 'sftp' | 'database'
  source_type_label: string
  access_mode: 'local' | 'sftp' | 'database'
  path: string
  owner: string
  status: 'pending' | 'connected' | 'failed'
  status_label: string
  config: Record<string, any>
  asset_count: number
  last_error: string
  created_at: string
  updated_at: string
}

export interface CheckupPreviewField {
  name: string
  business_name: string
  data_type: string
  nullable: boolean
  null_rate: number
  sensitivity_level: 'low' | 'medium' | 'high'
  sample_masked: string
}

export interface CheckupPreviewItem {
  relative_path: string
  sheet_name: string
  display_name: string
  technical_name: string
  encoding: string
  delimiter: string
  header_detected: boolean
  row_count: number
  field_count: number
  fields: CheckupPreviewField[]
  rows: Record<string, string>[]
  warnings: string[]
  asset_suggestion: {
    technical_name: string
    business_name: string
    domain: string
    confidence: number
    needs_review: boolean
  }
}

export interface CheckupPreviewResponse {
  source_id: string
  project_id: string
  preview_token: string
  expires_at: string
  items: CheckupPreviewItem[]
  errors: { file: string; message: string }[]
}

export interface CheckupAsset {
  id: string
  project_id: string
  data_source_id: string
  source_name: string
  source_system: string
  business_name: string
  technical_name: string
  domain: string
  relative_path: string
  sheet_name: string
  row_count: number
  field_count: number
  sensitivity_level: 'low' | 'medium' | 'high'
  quality_score: number | null
  owner_id: string
  created_at: string
  updated_at: string
}

export interface CheckupAssetDetail extends CheckupAsset {
  fields: (CheckupPreviewField & {
    id: string
    position: number
    distinct_count: number | null
  })[]
}

export const getCheckupSourceList = (params: any) => {
  return request.get<{ items: CheckupSource[]; total: number }>({
    url: '/checkup/source/list',
    params
  })
}

export const getCheckupSource = (projectId: string, id: string) => {
  return request.get<CheckupSource>({
    url: '/checkup/source/get',
    params: { projectId, id }
  })
}

export const createCheckupSource = (data: any) => {
  return request.post<CheckupSource>({ url: '/checkup/source/create', data })
}

export const previewCheckupSource = (data: any) => {
  return request.post<CheckupPreviewResponse>({ url: '/checkup/source/preview', data })
}

export const testCheckupSource = (data: { project_id: string; source_id: string }) => {
  return request.post<any>({
    url: `/checkup/source/test`,
    data
  })
}

export const suggestCheckupMapping = (data: any) => {
  return request.post<any>({ url: '/checkup/source/mapping', data })
}

export const confirmCheckupAssets = (data: any) => {
  return request.post<any>({ url: '/checkup/source/confirm', data })
}

export const getCheckupAssetList = (params: any) => {
  return request.get<{ items: CheckupAsset[]; total: number; stats: Record<string, number> }>({
    url: '/checkup/source/asset/list',
    params
  })
}

export const getCheckupAsset = (projectId: string, id: string) => {
  return request.get<CheckupAssetDetail>({
    url: '/checkup/source/asset/get',
    params: { projectId, id }
  })
}
