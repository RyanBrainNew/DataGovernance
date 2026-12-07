<template>
  <ContentWrap>
    <div class="agent-head">
      <div>
        <h2>AI 接入工作区</h2>
        <p>对话只负责发起，真实预览、确认单、资产写入和工具轨迹都由服务端完成。</p>
      </div>
      <div class="agent-head-actions">
        <el-select
          v-model="projectId"
          placeholder="选择进行中的体检项目"
          class="!w-320px"
          @change="handleProjectChange"
        >
          <el-option
            v-for="project in projects"
            :key="project.id"
            :label="`${project.hospital_name} · ${project.id}`"
            :value="project.id"
          />
        </el-select>
        <el-button :loading="mcpLoading" @click="loadMcp">
          <Icon icon="ep:refresh" class="mr-5px" />刷新 MCP
        </el-button>
      </div>
    </div>

    <el-alert
      v-if="!projects.length && !loading"
      type="warning"
      :closable="false"
      title="没有进行中的体检项目"
      description="请先在「体检项目」中创建并启动项目，再回来发起 AI 接入会话。"
    />
  </ContentWrap>

  <el-row :gutter="12">
    <el-col :span="15">
      <ContentWrap>
        <div class="agent-card-head">
          <div>
            <div class="agent-kicker">INTENT → TOOLS → CONFIRM</div>
            <h3>接入对话</h3>
          </div>
          <el-tag v-if="sessionId" type="success" effect="plain">会话 {{ sessionId }}</el-tag>
        </div>

        <div ref="messageBox" class="agent-messages">
          <div v-for="(message, index) in messages" :key="index" :class="['agent-message', message.role]">
            <div class="agent-avatar">{{ message.role === 'user' ? '你' : '澄' }}</div>
            <div class="agent-bubble">
              <div class="agent-message-name">{{ message.role === 'user' ? '操作人' : '接入助手' }}</div>
              <div class="agent-message-text">{{ message.text }}</div>
            </div>
          </div>
          <div v-if="busy" class="agent-message assistant">
            <div class="agent-avatar">澄</div>
            <div class="agent-bubble"><span class="agent-dots">•••</span></div>
          </div>
        </div>

        <div v-if="quickExamples.length" class="agent-quick">
          <el-button
            v-for="example in quickExamples"
            :key="example.label"
            size="small"
            round
            @click="input = example.text; sendMessage()"
          >
            {{ example.label }}
          </el-button>
        </div>

        <div class="agent-composer">
          <el-input
            v-model="input"
            type="textarea"
            :rows="3"
            :disabled="!sessionId || busy"
            placeholder="例如：接入 HIS 的 CSV 目录 C:\export\his"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <el-button
            type="primary"
            :loading="busy"
            :disabled="!sessionId || !input.trim()"
            @click="sendMessage"
          >
            发送
          </el-button>
        </div>
      </ContentWrap>
    </el-col>

    <el-col :span="9">
      <ContentWrap>
        <div class="agent-card-head">
          <div>
            <div class="agent-kicker">MCP REGISTRY</div>
            <h3>MCP 工具状态</h3>
          </div>
          <el-tag :type="mcpOnline ? 'success' : 'info'" effect="plain">
            {{ mcpOnline ? '在线' : '已注册' }}
          </el-tag>
        </div>

        <div v-loading="mcpLoading" class="mcp-list">
          <div v-for="service in mcp?.services || []" :key="service.name" class="mcp-item">
            <div class="mcp-item-top">
              <strong>{{ service.title }}</strong>
              <el-tag size="small" :type="service.reachable ? 'success' : 'warning'">
                {{ service.reachable ? '连通' : '未启动' }}
              </el-tag>
            </div>
            <div class="mcp-meta">{{ service.name }} · {{ service.transport }}</div>
            <div class="mcp-meta">{{ service.endpoint }}</div>
            <div class="mcp-tool-count">{{ service.tool_count }} 个工具</div>
          </div>
          <el-empty v-if="!mcp?.services?.length" description="没有注册的 MCP 服务" :image-size="56" />
        </div>

        <div class="agent-hint">
          HTTP 模式启动：<code>python -m app.mcp_server --http --port 8766</code>
        </div>
      </ContentWrap>
    </el-col>
  </el-row>

  <ContentWrap v-if="turn">
    <div class="agent-card-head">
      <div>
        <div class="agent-kicker">STRUCTURED SUGGESTION</div>
        <h3>结构化建议</h3>
      </div>
      <el-tag :type="turn.stage === 'committed' ? 'success' : 'warning'" effect="dark">
        {{ stageLabel(turn.stage) }}
      </el-tag>
    </div>

    <el-descriptions v-if="turn.source" :column="4" border class="mb-12px">
      <el-descriptions-item label="数据源">{{ turn.source.name }}</el-descriptions-item>
      <el-descriptions-item label="系统">{{ turn.source.system || '—' }}</el-descriptions-item>
      <el-descriptions-item label="方式">{{ turn.source.source_type || '—' }}</el-descriptions-item>
      <el-descriptions-item label="状态">{{ turn.source.status || '—' }}</el-descriptions-item>
      <el-descriptions-item label="路径" :span="4">{{ turn.source.path || '—' }}</el-descriptions-item>
    </el-descriptions>

    <div v-if="turn.preview" class="agent-preview-stats">
      <span><strong>{{ turn.preview.items?.length || 0 }}</strong> 个真实对象</span>
      <span><strong>{{ totalFields(turn.preview.items) }}</strong> 个字段</span>
      <span><strong>{{ turn.assets?.length || 0 }}</strong> 个待确认资产</span>
    </div>

    <el-table v-if="turn.assets?.length" :data="turn.assets" size="small" max-height="320">
      <el-table-column prop="technical_name" label="技术名" min-width="170" />
      <el-table-column prop="business_name" label="业务名" min-width="180" />
      <el-table-column prop="domain" label="业务域" width="110" />
      <el-table-column prop="row_count" label="行数" width="90" align="right" />
      <el-table-column prop="field_count" label="字段" width="80" align="right" />
    </el-table>

    <div v-if="turn.confirmation" class="agent-confirmation">
      <div>
        <div class="agent-confirmation-title">
          人工确认门禁
          <el-tag size="small" :type="turn.confirmation.status === 'committed' ? 'success' : 'warning'">
            {{ turn.confirmation.status }}
          </el-tag>
        </div>
        <div class="agent-meta-line">确认单：{{ turn.confirmation.id }}</div>
        <div class="agent-meta-line">
          操作人：{{ turn.confirmation.actor }} · 创建：{{ formatTime(turn.confirmation.created_at) }}
        </div>
        <div class="agent-meta-line">
          摘要：{{ turn.confirmation.summary?.notice || turn.confirmation.summary?.assets + ' 个资产' }}
        </div>
      </div>
      <el-button
        type="primary"
        :loading="confirmLoading"
        :disabled="turn.confirmation.status !== 'pending'"
        v-hasPermi="['checkup:agent:confirm']"
        @click="confirmSuggestion"
      >
        确认并执行
      </el-button>
    </div>
  </ContentWrap>

  <ContentWrap v-if="trace.length">
    <div class="agent-card-head">
      <div>
        <div class="agent-kicker">AUDITABLE TRACE</div>
        <h3>工具轨迹</h3>
      </div>
      <span class="agent-muted">{{ trace.length }} 次调用</span>
    </div>
    <el-table :data="trace" size="small">
      <el-table-column prop="tool_name" label="工具" min-width="190" />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <el-tag size="small" :type="row.kind === 'write' ? 'warning' : 'info'">
            {{ row.kind === 'write' ? '写入' : '读取' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="actor" label="Actor" width="150" />
      <el-table-column prop="latency_ms" label="耗时" width="90">
        <template #default="{ row }">{{ row.latency_ms }} ms</template>
      </el-table-column>
      <el-table-column label="时间" width="160">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
    </el-table>
  </ContentWrap>
</template>

<script lang="ts" setup>
import * as AgentApi from '@/api/checkup/agent'
import * as CheckupApi from '@/api/checkup/project'
import { ElMessage } from 'element-plus'
import { useRoute } from 'vue-router'

defineOptions({ name: 'CheckupAgent' })

const route = useRoute()
const loading = ref(true)
const projects = ref<CheckupApi.CheckupProject[]>([])
const projectId = ref('')
const sessionId = ref('')
const messages = ref<{ role: 'user' | 'assistant'; text: string }[]>([])
const input = ref('')
const busy = ref(false)
const confirmLoading = ref(false)
const turn = ref<any>(null)
const trace = ref<AgentApi.AgentTrace[]>([])
const mcp = ref<AgentApi.AgentMcpStatus>()
const mcpLoading = ref(false)
const examples = ref<Record<string, string>>({})
const messageBox = ref<HTMLElement>()

const mcpOnline = computed(() => !!mcp.value?.services?.some((service) => service.reachable))
const quickExamples = computed<{ label: string; text: string }[]>(() => {
  const items: { label: string; text: string }[] = []
  if (examples.value.csv_directory) {
    items.push({ label: '示例：HIS CSV 目录', text: `接入 HIS 的 CSV 目录 ${examples.value.csv_directory}` })
  }
  if (examples.value.five_system_his) {
    items.push({ label: '示例：五系统 HIS', text: `接入五系统仿真包的 HIS 目录 ${examples.value.five_system_his}` })
  }
  items.push({ label: '示例：SFTP 病案首页', text: '我要接 SFTP 的病案首页' })
  return items
})

const stageLabel = (stage: string) =>
  ({ collecting: '等待输入', sftp_collecting: '等待 SFTP', sftp_ready: 'SFTP 待连接', preview_ready: '待人工确认', committed: '已执行' }[stage] || stage)

const formatTime = (value?: string) => (value ? value.replace('T', ' ').slice(0, 16) : '—')
const totalFields = (items: any[] = []) => items.reduce((sum, item) => sum + (item.field_count || 0), 0)

const scrollMessages = async () => {
  await nextTick()
  if (messageBox.value) messageBox.value.scrollTop = messageBox.value.scrollHeight
}

const appendMessage = (role: 'user' | 'assistant', text: string) => {
  messages.value.push({ role, text })
  scrollMessages()
}

const loadMcp = async () => {
  mcpLoading.value = true
  try {
    mcp.value = await AgentApi.getAgentMcpStatus()
  } finally {
    mcpLoading.value = false
  }
}

const loadProjects = async () => {
  loading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({ status: 'active', limit: 100, offset: 0 })
    projects.value = data.items
    const requested = typeof route.query.projectId === 'string' ? route.query.projectId : ''
    projectId.value = projects.value.some((item) => item.id === requested)
      ? requested
      : projects.value[0]?.id || ''
    if (projectId.value) await createSession()
  } finally {
    loading.value = false
  }
}

const createSession = async () => {
  if (!projectId.value) return
  sessionId.value = ''
  messages.value = []
  turn.value = null
  trace.value = []
  const data = await AgentApi.createAgentSession(projectId.value)
  sessionId.value = data.session.id
  examples.value = data.examples || {}
  appendMessage('assistant', data.reply)
}

const handleProjectChange = async () => {
  await createSession()
}

const sendMessage = async () => {
  const text = input.value.trim()
  if (!text || !sessionId.value || busy.value) return
  appendMessage('user', text)
  input.value = ''
  busy.value = true
  try {
    const data = await AgentApi.sendAgentMessage(sessionId.value, text)
    appendMessage('assistant', data.reply)
    turn.value = data
    if (data.trace) trace.value = data.trace
  } finally {
    busy.value = false
  }
}

const confirmSuggestion = async () => {
  if (!turn.value?.confirmation?.id) return
  confirmLoading.value = true
  try {
    const data = await AgentApi.confirmAgent(turn.value.confirmation.id)
    appendMessage('assistant', data.reply)
    turn.value = data
    trace.value = data.trace || []
    ElMessage.success('AI 建议已确认执行')
  } finally {
    confirmLoading.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadMcp(), loadProjects()])
})
</script>

<style scoped>
.agent-head,
.agent-card-head,
.agent-head-actions,
.mcp-item-top,
.agent-confirmation {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.agent-head h2,
.agent-card-head h3 {
  margin: 0;
}

.agent-head p {
  margin: 4px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-head-actions {
  flex: none;
}

.agent-kicker {
  margin-bottom: 3px;
  color: var(--el-color-primary);
  font-family: monospace;
  font-size: 9px;
  letter-spacing: 0.1em;
}

.agent-messages {
  display: flex;
  height: 370px;
  flex-direction: column;
  gap: 12px;
  margin-top: 14px;
  padding: 14px;
  overflow: auto;
  background: var(--el-fill-color-lighter);
  border-radius: 10px;
}

.agent-message {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.agent-message.user {
  flex-direction: row-reverse;
}

.agent-avatar {
  display: grid;
  width: 28px;
  height: 28px;
  flex: none;
  place-items: center;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
}

.agent-bubble {
  max-width: 82%;
  padding: 9px 11px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 3px 10px 10px 10px;
}

.agent-message.user .agent-bubble {
  background: var(--el-color-primary-light-9);
  border-radius: 10px 3px 10px 10px;
}

.agent-message-name {
  margin-bottom: 2px;
  color: var(--el-text-color-secondary);
  font-size: 10px;
}

.agent-message-text {
  font-size: 13px;
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
}

.agent-dots {
  color: var(--el-text-color-secondary);
  letter-spacing: 3px;
}

.agent-quick {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.agent-composer {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  margin-top: 10px;
}

.agent-composer .el-textarea {
  flex: 1;
}

.mcp-list {
  min-height: 170px;
  margin-top: 12px;
}

.mcp-item {
  padding: 12px;
  background: var(--el-fill-color-lighter);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}

.mcp-meta {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-family: monospace;
  font-size: 10px;
  word-break: break-all;
}

.mcp-tool-count {
  margin-top: 8px;
  color: var(--el-color-primary);
  font-size: 12px;
  font-weight: 600;
}

.agent-hint {
  margin-top: 12px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
  line-height: 1.7;
}

.agent-hint code {
  font-size: 10px;
}

.agent-preview-stats {
  display: flex;
  gap: 20px;
  margin: 10px 0 12px;
  padding: 10px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-preview-stats strong {
  margin-right: 3px;
  color: var(--el-text-color-primary);
  font-size: 17px;
}

.agent-confirmation {
  margin-top: 14px;
  padding: 12px;
  background: var(--el-color-warning-light-9);
  border: 1px solid var(--el-color-warning-light-7);
  border-radius: 8px;
}

.agent-confirmation-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  font-weight: 600;
}

.agent-meta-line {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.agent-muted {
  color: var(--el-text-color-secondary);
  font-size: 11px;
}
</style>
