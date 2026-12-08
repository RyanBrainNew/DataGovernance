<template>
  <ContentWrap>
    <el-form class="-mb-15px" :inline="true" label-width="78px">
      <el-form-item label="体检项目">
        <el-select
          v-model="projectId"
          filterable
          placeholder="选择进行中的项目"
          class="!w-360px"
          @change="handleProjectChange"
        >
          <el-option
            v-for="project in projects"
            :key="project.id"
            :label="`${project.hospital_name} · ${project.id}`"
            :value="project.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button
          type="primary"
          :loading="scanning"
          :disabled="!projectId"
          @click="handleRunScan"
          v-hasPermi="['checkup:scan:run']"
        >
          <Icon icon="ep:video-play" class="mr-5px" />执行扫描
        </el-button>
        <el-button :disabled="!projectId" @click="loadScans">刷新</el-button>
      </el-form-item>
    </el-form>
    <el-alert
      v-if="!projects.length && !projectLoading"
      class="mt-16px"
      type="warning"
      :closable="false"
      title="还没有进行中的体检项目"
      description="请先启动项目并完成数据接入。"
    />
  </ContentWrap>

  <template v-if="projectId">
    <el-row :gutter="12" class="mb-12px">
      <el-col :span="6">
        <el-card shadow="never" class="scan-stat">
          <div class="scan-stat-label">资产 / 字段</div>
          <div class="scan-stat-value">{{ currentScan?.stats.assets || 0 }} / {{ currentScan?.stats.fields || 0 }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="scan-stat">
          <div class="scan-stat-label">执行规则</div>
          <div class="scan-stat-value">{{ currentScan?.stats.rules || 0 }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="scan-stat">
          <div class="scan-stat-label">问题</div>
          <div class="scan-stat-value scan-danger">{{ findingStats.high || 0 }} 高 / {{ findingStats.medium || 0 }} 中</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="scan-stat">
          <div class="scan-stat-label">最近扫描</div>
          <div class="scan-stat-value">{{ currentScan ? scanStatusLabel(currentScan.status) : '未扫描' }}</div>
        </el-card>
      </el-col>
    </el-row>

    <ContentWrap>
      <div class="scan-head">
        <div>
          <div class="scan-title">扫描历史</div>
          <div class="scan-muted">每次扫描记录规则目录版本、规则状态、耗时和错误。</div>
        </div>
        <el-button link type="primary" @click="openRuns(currentScan)" :disabled="!currentScan">
          查看最近规则状态
        </el-button>
      </div>
      <el-table v-loading="scanLoading" :data="scans" row-key="id" class="mt-12px">
        <el-table-column label="扫描编号" prop="id" min-width="170" />
        <el-table-column label="状态" width="110">
          <template #default="scope">
            <el-tag :type="scanStatusType(scope.row.status)">{{ scanStatusLabel(scope.row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="规则版本" prop="rule_catalog_version" width="110" />
        <el-table-column label="结果" min-width="260">
          <template #default="scope">
            {{ scope.row.stats.assets || 0 }} 资产 ·
            {{ scope.row.stats.rules || 0 }} 规则 ·
            {{ scope.row.stats.findings || 0 }} 问题 ·
            {{ scope.row.stats.duration_ms || 0 }}ms
          </template>
        </el-table-column>
        <el-table-column label="完成时间" width="160">
          <template #default="scope">{{ formatDateTime(scope.row.finished_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="openRuns(scope.row)">规则状态</el-button>
            <el-button link type="primary" @click="selectScan(scope.row)">查看问题</el-button>
            <el-button
              v-if="['failed', 'partial'].includes(scope.row.status)"
              link
              type="primary"
              v-hasPermi="['checkup:scan:run']"
              @click="handleRetryScan(scope.row)"
            >
              重试
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </ContentWrap>

    <ContentWrap>
      <div class="scan-head">
        <div>
          <div class="scan-title">问题清单</div>
          <div class="scan-muted">证据和样例已脱敏；v0 只做确定性规则检测。</div>
        </div>
        <el-input
          v-model="findingQuery.q"
          placeholder="规则、资产或影响"
          clearable
          class="!w-220px"
          @keyup.enter="handleFindingQuery"
        />
      </div>
      <el-form class="mt-8px" :model="findingQuery" :inline="true" label-width="68px">
        <el-form-item label="严重级别">
          <el-select v-model="findingQuery.severity" clearable placeholder="全部" class="!w-120px">
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="findingQuery.status" clearable placeholder="全部" class="!w-140px">
            <el-option label="待确认" value="pending" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="误报" value="false_positive" />
            <el-option label="已整改" value="remediated" />
            <el-option label="已复核" value="verified" />
          </el-select>
        </el-form-item>
        <el-form-item label="系统">
          <el-select v-model="findingQuery.system" clearable placeholder="全部" class="!w-130px">
            <el-option
              v-for="system in currentProject?.scope.systems || []"
              :key="system.code"
              :label="system.name || system.code"
              :value="system.code"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="规则">
          <el-select v-model="findingQuery.ruleId" clearable filterable placeholder="全部" class="!w-170px">
            <el-option v-for="rule in ruleCatalog" :key="rule.id" :label="`${rule.id} ${rule.name}`" :value="rule.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="handleFindingQuery">筛选</el-button>
          <el-button @click="resetFindingQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="findingLoading" :data="findings" row-key="id">
        <el-table-column label="问题" min-width="300">
          <template #default="scope">
            <div class="scan-finding-title">
              <el-tag :type="severityType(scope.row.severity)" size="small">
                {{ severityLabel(scope.row.severity) }}
              </el-tag>
              <strong>{{ scope.row.rule_id }}</strong>
              <span>{{ scope.row.rule_name }}</span>
            </div>
            <div class="scan-muted">{{ scope.row.asset_name }} · {{ scope.row.technical_name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="影响条数" width="100" align="center">
          <template #default="scope">{{ scope.row.affected_count }}</template>
        </el-table-column>
        <el-table-column label="责任人" prop="owner" width="120" />
        <el-table-column label="截止日期" width="110">
          <template #default="scope">{{ scope.row.due_date || '—' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="scope">
            <el-tag size="small" effect="plain">{{ findingStatusLabel(scope.row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="首次 / 最近" width="190">
          <template #default="scope">
            {{ formatDateTime(scope.row.first_seen) }}<br />
            <span class="scan-muted">{{ formatDateTime(scope.row.last_seen) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="openFinding(scope.row)">详情</el-button>
            <el-button
              link
              type="primary"
              v-hasPermi="['checkup:finding:manage']"
              @click="openAction(scope.row)"
            >
              处理
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <Pagination
        :total="findingTotal"
        v-model:page="findingQuery.pageNo"
        v-model:limit="findingQuery.pageSize"
        @pagination="loadFindings"
      />
    </ContentWrap>
  </template>

  <el-drawer v-model="runsVisible" title="规则执行状态" size="720px">
    <div v-loading="runsLoading">
      <el-table :data="runs" size="small">
        <el-table-column label="规则" prop="rule_id" width="110" />
        <el-table-column label="状态" width="120">
          <template #default="scope">
            <el-tag :type="runStatusType(scope.row.status)" size="small">{{ runStatusLabel(scope.row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="影响" prop="affected_count" width="80" align="center" />
        <el-table-column label="证据 / 错误" min-width="320">
          <template #default="scope">
            <div v-if="scope.row.error" class="scan-danger">{{ scope.row.error }}</div>
            <div v-else class="scan-muted">{{ JSON.stringify(scope.row.evidence) }}</div>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </el-drawer>

  <el-drawer v-model="findingVisible" title="问题详情" size="720px">
    <div v-loading="findingDetailLoading">
      <template v-if="findingDetail">
        <div class="scan-finding-title">
          <el-tag :type="severityType(findingDetail.severity)">{{ severityLabel(findingDetail.severity) }}</el-tag>
          <strong>{{ findingDetail.rule_id }}</strong>
          <span>{{ findingDetail.rule_name }}</span>
        </div>
        <el-descriptions :column="2" border class="mt-12px">
          <el-descriptions-item label="资产">{{ findingDetail.asset_name }}</el-descriptions-item>
          <el-descriptions-item label="字段">{{ findingDetail.field_names.join('、') || '—' }}</el-descriptions-item>
          <el-descriptions-item label="影响条数">{{ findingDetail.affected_count }}</el-descriptions-item>
          <el-descriptions-item label="责任人">{{ findingDetail.owner }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ findingDetail.status_label }}</el-descriptions-item>
          <el-descriptions-item label="截止日期">{{ findingDetail.due_date || '—' }}</el-descriptions-item>
          <el-descriptions-item label="来源系统">{{ findingDetail.source_system || '—' }}</el-descriptions-item>
          <el-descriptions-item label="首次发现">{{ formatDateTime(findingDetail.first_seen) }}</el-descriptions-item>
          <el-descriptions-item label="最近发现">{{ formatDateTime(findingDetail.last_seen) }}</el-descriptions-item>
        </el-descriptions>
        <div class="scan-section-title">状态历史</div>
        <el-table :data="findingEvents" size="small" v-loading="findingEventsLoading">
          <el-table-column label="时间" width="150">
            <template #default="scope">{{ formatDateTime(scope.row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="变更" min-width="170">
            <template #default="scope">
              {{ scope.row.from_status_label || '—' }} →
              {{ scope.row.to_status_label || '—' }}
            </template>
          </el-table-column>
          <el-table-column label="责任人" prop="owner" width="100" />
          <el-table-column label="操作人" prop="actor" width="130" />
          <el-table-column label="备注" prop="note" min-width="140" />
        </el-table>
        <div class="scan-section-title">业务影响</div>
        <div>{{ findingDetail.impact }}</div>
        <div class="scan-section-title">整改建议</div>
        <div>{{ findingDetail.recommendation }}</div>
        <div class="scan-section-title">证据（已脱敏）</div>
        <pre class="scan-evidence">{{ JSON.stringify(findingDetail.evidence, null, 2) }}</pre>
      </template>
    </div>
  </el-drawer>

  <el-dialog v-model="findingActionVisible" title="处理问题" width="560px">
    <el-form label-width="96px">
      <el-form-item label="当前问题">
        <span>{{ actionFinding?.rule_id }} {{ actionFinding?.rule_name }}</span>
      </el-form-item>
      <el-form-item label="变更状态">
        <el-select v-model="actionForm.status" clearable placeholder="仅更新责任人/截止日期" class="!w-full">
          <el-option
            v-for="item in actionStatusOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="责任人">
        <el-input v-model="actionForm.owner" maxlength="40" />
      </el-form-item>
      <el-form-item label="截止日期">
        <el-date-picker
          v-model="actionForm.dueDate"
          type="date"
          value-format="YYYY-MM-DD"
          placeholder="选择截止日期"
          class="!w-full"
        />
      </el-form-item>
      <el-form-item v-if="actionForm.status === 'false_positive'" label="误报原因">
        <el-input
          v-model="actionForm.reason"
          type="textarea"
          :rows="3"
          maxlength="500"
          placeholder="必填：说明为什么判定为误报"
        />
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="actionForm.note" type="textarea" :rows="2" maxlength="500" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="findingActionVisible = false">取消</el-button>
      <el-button type="primary" :loading="findingActionSaving" @click="submitAction">
        保存
      </el-button>
    </template>
  </el-dialog>
</template>

<script lang="ts" setup>
import * as CheckupApi from '@/api/checkup/project'
import * as ScanApi from '@/api/checkup/scan'
import { ElMessage } from 'element-plus'
import { useRoute } from 'vue-router'

defineOptions({ name: 'CheckupScan' })
const route = useRoute()

const projectLoading = ref(false)
const projects = ref<CheckupApi.CheckupProject[]>([])
const projectId = ref('')
const scanning = ref(false)
const scanLoading = ref(false)
const scans = ref<ScanApi.CheckupScan[]>([])
const currentScan = ref<ScanApi.CheckupScan>()
const findingLoading = ref(false)
const findings = ref<ScanApi.CheckupFinding[]>([])
const findingTotal = ref(0)
const findingStats = ref<Record<string, number>>({})
const ruleCatalog = ref<any[]>([])
const runsVisible = ref(false)
const runsLoading = ref(false)
const runs = ref<any[]>([])
const findingVisible = ref(false)
const findingDetailLoading = ref(false)
const findingDetail = ref<ScanApi.CheckupFinding>()
const findingEvents = ref<ScanApi.CheckupFindingEvent[]>([])
const findingEventsLoading = ref(false)
const findingActionVisible = ref(false)
const findingActionSaving = ref(false)
const actionFinding = ref<ScanApi.CheckupFinding>()
const actionForm = reactive({
  status: '',
  owner: '',
  dueDate: '',
  reason: '',
  note: ''
})

const currentProject = computed(() => projects.value.find((item) => item.id === projectId.value))

const actionStatusOptions = computed(() => {
  const transitions: Record<string, { value: string; label: string }[]> = {
    pending: [
      { value: 'confirmed', label: '已确认' },
      { value: 'false_positive', label: '误报' }
    ],
    confirmed: [
      { value: 'remediated', label: '已整改' },
      { value: 'false_positive', label: '误报' },
      { value: 'pending', label: '退回待确认' }
    ],
    false_positive: [
      { value: 'pending', label: '重新打开' },
      { value: 'confirmed', label: '改为已确认' }
    ],
    remediated: [
      { value: 'verified', label: '已复核' },
      { value: 'confirmed', label: '退回已确认' }
    ],
    verified: [{ value: 'confirmed', label: '退回已确认' }]
  }
  return transitions[actionFinding.value?.status || 'pending'] || []
})

const findingQuery = reactive({
  pageNo: 1,
  pageSize: 20,
  scanId: '',
  severity: '',
  status: '',
  ruleId: '',
  system: '',
  q: ''
})

const loadProjects = async () => {
  projectLoading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({ status: 'active', limit: 100, offset: 0 })
    projects.value = data.items
    const requested = typeof route.query.projectId === 'string' ? route.query.projectId : ''
    if (!projectId.value && requested && data.items.some((item) => item.id === requested)) {
      projectId.value = requested
    } else if (!projectId.value && data.items.length) {
      projectId.value = data.items[0].id
    }
  } finally {
    projectLoading.value = false
  }
}

const loadCatalog = async () => {
  const data = await ScanApi.getRuleCatalog()
  ruleCatalog.value = data.items
}

const loadScans = async () => {
  if (!projectId.value) return
  scanLoading.value = true
  try {
    const data = await ScanApi.getCheckupScanList({ projectId: projectId.value, limit: 50, offset: 0 })
    scans.value = data.items
    currentScan.value = data.items[0]
    if (currentScan.value) {
      findingQuery.scanId = currentScan.value.id
    }
    await loadFindings()
  } finally {
    scanLoading.value = false
  }
}

const loadFindings = async () => {
  if (!projectId.value) return
  findingLoading.value = true
  try {
    const data = await ScanApi.getCheckupFindingList({
      projectId: projectId.value,
      scanId: findingQuery.scanId || undefined,
      severity: findingQuery.severity || undefined,
      status: findingQuery.status || undefined,
      ruleId: findingQuery.ruleId || undefined,
      system: findingQuery.system || undefined,
      q: findingQuery.q || undefined,
      limit: findingQuery.pageSize,
      offset: (findingQuery.pageNo - 1) * findingQuery.pageSize
    })
    findings.value = data.items
    findingTotal.value = data.total
    findingStats.value = data.stats
  } finally {
    findingLoading.value = false
  }
}

const handleProjectChange = async () => {
  findingQuery.scanId = ''
  findingQuery.pageNo = 1
  await loadScans()
}

const handleRunScan = async () => {
  if (!projectId.value) return
  scanning.value = true
  try {
    const result = await ScanApi.runCheckupScan({ project_id: projectId.value })
    ElMessage.success(`扫描完成：${result.stats.findings || 0} 条问题`)
    await loadScans()
  } finally {
    scanning.value = false
  }
}

const handleRetryScan = async (scan: ScanApi.CheckupScan) => {
  try {
    const result = await ScanApi.retryCheckupScan(projectId.value, scan.id)
    ElMessage.success(`重试完成：${result.id}`)
    await loadScans()
  } catch (error) {
    ElMessage.error('扫描重试失败')
  }
}

const selectScan = async (scan: ScanApi.CheckupScan) => {
  currentScan.value = scan
  findingQuery.scanId = scan.id
  findingQuery.pageNo = 1
  await loadFindings()
}

const handleFindingQuery = () => {
  findingQuery.pageNo = 1
  loadFindings()
}

const resetFindingQuery = () => {
  findingQuery.severity = ''
  findingQuery.status = ''
  findingQuery.ruleId = ''
  findingQuery.system = ''
  findingQuery.q = ''
  handleFindingQuery()
}

const openRuns = async (scan?: ScanApi.CheckupScan) => {
  if (!scan) return
  runsVisible.value = true
  runsLoading.value = true
  try {
    runs.value = (await ScanApi.getCheckupScanRuns(projectId.value, scan.id)).items
  } finally {
    runsLoading.value = false
  }
}

const openFinding = async (row: ScanApi.CheckupFinding) => {
  findingVisible.value = true
  findingDetailLoading.value = true
  findingEventsLoading.value = true
  try {
    const [detail, events] = await Promise.all([
      ScanApi.getCheckupFinding(projectId.value, row.id),
      ScanApi.getCheckupFindingEvents(projectId.value, row.id)
    ])
    findingDetail.value = detail
    findingEvents.value = events.items
  } finally {
    findingDetailLoading.value = false
    findingEventsLoading.value = false
  }
}

const openAction = (row: ScanApi.CheckupFinding) => {
  actionFinding.value = row
  actionForm.status = ''
  actionForm.owner = row.owner
  actionForm.dueDate = row.due_date || ''
  actionForm.reason = ''
  actionForm.note = ''
  findingActionVisible.value = true
}

const submitAction = async () => {
  if (!actionFinding.value) return
  if (actionForm.status === 'false_positive' && !actionForm.reason.trim()) {
    ElMessage.error('标记误报必须填写原因')
    return
  }
  findingActionSaving.value = true
  try {
    await ScanApi.updateCheckupFinding(projectId.value, actionFinding.value.id, {
      status: actionForm.status || undefined,
      owner: actionForm.owner,
      due_date: actionForm.dueDate || '',
      false_positive_reason: actionForm.reason,
      note: actionForm.note
    })
    ElMessage.success('问题已更新')
    findingActionVisible.value = false
    await loadFindings()
    if (findingVisible.value && findingDetail.value?.id === actionFinding.value.id) {
      await openFinding(actionFinding.value)
    }
  } finally {
    findingActionSaving.value = false
  }
}

const severityType = (value: string): any =>
  ({ high: 'danger', medium: 'warning', low: 'info' })[value] || 'info'
const severityLabel = (value: string) => ({ high: '高', medium: '中', low: '低' })[value] || value
const scanStatusType = (value: string): any =>
  ({ completed: 'success', partial: 'warning', failed: 'danger', running: 'primary' })[value] || 'info'
const scanStatusLabel = (value: string) =>
  ({ completed: '已完成', partial: '部分完成', failed: '失败', running: '执行中', queued: '排队中' })[value] || value
const runStatusType = (value: string): any =>
  ({ pass: 'success', fail: 'danger', not_applicable: 'info', error: 'warning' })[value] || 'info'
const runStatusLabel = (value: string) =>
  ({ pass: '通过', fail: '失败', not_applicable: '不适用', error: '错误' })[value] || value
const findingStatusLabel = (value: string) =>
  ({ pending: '待确认', confirmed: '已确认', false_positive: '误报', remediated: '已整改', verified: '已复核', closed: '已关闭' })[value] || value
const formatDateTime = (value?: string) => (value ? value.replace('T', ' ').slice(0, 16) : '—')

onMounted(async () => {
  await Promise.all([loadProjects(), loadCatalog()])
  if (projectId.value) {
    await loadScans()
    const requested = typeof route.query.findingId === 'string' ? route.query.findingId : ''
    if (requested) {
      const row = findings.value.find((item) => item.id === requested)
      if (row) {
        await openFinding(row)
      }
    }
  }
})
</script>

<style scoped>
.scan-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.scan-title {
  color: var(--el-text-color-primary);
  font-size: 17px;
  font-weight: 600;
}

.scan-muted {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.scan-stat {
  border-color: var(--el-border-color-lighter);
}

.scan-stat-label {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.scan-stat-value {
  margin-top: 4px;
  font-size: 22px;
  font-weight: 600;
}

.scan-danger {
  color: var(--el-color-danger);
}

.scan-finding-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.scan-section-title {
  margin: 18px 0 8px;
  color: var(--el-text-color-primary);
  font-size: 14px;
  font-weight: 600;
}

.scan-evidence {
  max-height: 320px;
  overflow: auto;
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
  color: var(--el-text-color-regular);
  font-size: 12px;
  white-space: pre-wrap;
}
</style>
