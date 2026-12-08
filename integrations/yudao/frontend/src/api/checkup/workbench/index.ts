import request from '@/config/axios'
import type {
  CheckupProject
} from '@/api/checkup/project'
import type {
  CheckupReport,
  CheckupDelivery
} from '@/api/checkup/report'
import type {
  CheckupScan,
  CheckupFinding
} from '@/api/checkup/scan'
import type {
  CheckupSource
} from '@/api/checkup/source'
import type {
  AgentProjectStatus
} from '@/api/checkup/agent'

export interface WorkbenchSourceStats {
  total: number
  connected: number
  pending: number
  failed: number
  items: CheckupSource[]
}

export interface WorkbenchAssetStats {
  total: number
  rows: number
  fields: number
  sensitivity: Record<'high' | 'medium' | 'low', number>
  domains: { name: string; count: number }[]
}

export interface WorkbenchRuleFinding {
  rule_id: string
  rule_name: string
  dimension: string
  severity: string
  count: number
  affected_count: number
}

export interface WorkbenchEvent {
  id: number
  entity_type: string
  entity_id: string
  action: string
  label: string
  actor: string
  detail: Record<string, any>
  created_at: string
}

export interface CheckupWorkbench {
  project: CheckupProject
  sources: WorkbenchSourceStats
  assets: WorkbenchAssetStats
  scan: {
    total: number
    latest: CheckupScan | null
    items: CheckupScan[]
  }
  findings: {
    total: number
    severity: Record<'high' | 'medium' | 'low', number>
    status: Record<string, number>
    by_rule: WorkbenchRuleFinding[]
    recent: CheckupFinding[]
  }
  report: {
    total: number
    latest: CheckupReport | null
  }
  delivery: {
    status: 'none' | 'pending' | 'confirmed'
    item: CheckupDelivery | null
  }
  agent: AgentProjectStatus
  events: WorkbenchEvent[]
}

export const getCheckupWorkbench = (projectId: string) => {
  return request.get<CheckupWorkbench>({ url: `/checkup/workbench/${projectId}` })
}
