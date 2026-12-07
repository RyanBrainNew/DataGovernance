import request from '@/config/axios'

export interface AgentMcpService {
  name: string
  title: string
  transport: string
  endpoint: string
  status: 'online' | 'registered'
  reachable: boolean
  tool_count: number
}

export interface AgentMcpStatus {
  services: AgentMcpService[]
  tools: string[]
}

export interface AgentProjectStatus {
  project_id: string
  hospital_name: string
  last_session_id: string
  last_session_at: string
  last_session_stage: string
  last_session_actor: string
  pending_confirmations: number
  last_suggestion: string
  last_trace_at: string
  last_confirmation: any
}

export interface AgentSessionResponse {
  session: { id: string; stage: string; project_id: string }
  project: { id: string; hospital_name: string; owner: string; status: string }
  reply: string
  examples: Record<string, string>
}

export interface AgentTrace {
  id: number
  tool_name: string
  kind: 'read' | 'write'
  actor: string
  args: Record<string, any>
  result: Record<string, any>
  latency_ms: number
  created_at: string
}

export const getAgentExamples = () => {
  return request.get<Record<string, string>>({ url: '/checkup/agent/examples' })
}

export const getAgentMcpStatus = () => {
  return request.get<AgentMcpStatus>({ url: '/checkup/agent/mcp-status' })
}

export const getAgentProjectStatus = (projectId: string) => {
  return request.get<AgentProjectStatus>({
    url: '/checkup/agent/project-status',
    params: { projectId }
  })
}

export const createAgentSession = (projectId: string) => {
  return request.post<AgentSessionResponse>({
    url: '/checkup/agent/session',
    data: { projectId }
  })
}

export const sendAgentMessage = (sessionId: string, message: string) => {
  return request.post<any>({
    url: '/checkup/agent/message',
    data: { sessionId, message }
  })
}

export const confirmAgent = (confirmationId: string) => {
  return request.post<any>({
    url: '/checkup/agent/confirm',
    data: { confirmationId }
  })
}

export const getAgentTrace = (projectId: string, limit = 50) => {
  return request.get<{ items: AgentTrace[] }>({
    url: '/checkup/agent/trace',
    params: { projectId, limit }
  })
}
