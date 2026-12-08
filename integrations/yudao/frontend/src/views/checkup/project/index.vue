<template>
  <ContentWrap>
    <el-row :gutter="12" class="mb-12px">
      <el-col :span="6">
        <el-card shadow="never" class="checkup-stat">
          <div class="checkup-stat-label">全部项目</div>
          <div class="checkup-stat-value">{{ total }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="checkup-stat">
          <div class="checkup-stat-label">待启动</div>
          <div class="checkup-stat-value">{{ stats.draft || 0 }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="checkup-stat">
          <div class="checkup-stat-label">进行中</div>
          <div class="checkup-stat-value">{{ stats.active || 0 }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="checkup-stat">
          <div class="checkup-stat-label">已归档</div>
          <div class="checkup-stat-value">{{ stats.archived || 0 }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-form class="-mb-15px" :model="queryParams" :inline="true" label-width="68px">
      <el-form-item label="项目搜索">
        <el-input
          v-model="queryParams.q"
          placeholder="医院、项目编号、负责人"
          clearable
          class="!w-260px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="queryParams.status" placeholder="全部状态" clearable class="!w-180px">
          <el-option label="待启动" value="draft" />
          <el-option label="进行中" value="active" />
          <el-option label="已归档" value="archived" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="handleQuery"><Icon icon="ep:search" class="mr-5px" />搜索</el-button>
        <el-button @click="resetQuery"><Icon icon="ep:refresh" class="mr-5px" />重置</el-button>
        <el-button type="primary" plain @click="openForm()" v-hasPermi="['checkup:project:create']">
          <Icon icon="ep:plus" class="mr-5px" />新建体检项目
        </el-button>
      </el-form-item>
    </el-form>
  </ContentWrap>

  <ContentWrap>
    <el-table v-loading="loading" :data="list" row-key="id">
      <el-table-column label="医院" min-width="240">
        <template #default="scope">
          <div class="checkup-hospital">{{ scope.row.hospital_name }}</div>
          <div class="checkup-code">{{ scope.row.id }}</div>
        </template>
      </el-table-column>
      <el-table-column label="级别" prop="hospital_level" width="110" />
      <el-table-column label="负责人" prop="owner" width="100" />
      <el-table-column label="周期" width="180">
        <template #default="scope">
          {{ scope.row.start_date }} → {{ scope.row.end_date }}
        </template>
      </el-table-column>
      <el-table-column label="范围" min-width="180">
        <template #default="scope">
          <el-tag
            v-for="system in scope.row.scope.systems"
            :key="system.code"
            size="small"
            class="mr-4px"
          >
            {{ system.code }}
          </el-tag>
          <span class="checkup-muted">{{ scope.row.scope.table_budget }} 张表</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="scope">
          <el-tag :type="statusType(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" width="150">
        <template #default="scope">{{ formatDateTime(scope.row.updated_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="230" fixed="right">
        <template #default="scope">
          <el-button link type="primary" @click="openDetail(scope.row)">详情</el-button>
          <el-button
            v-if="scope.row.status === 'draft'"
            link
            type="primary"
            @click="openForm(scope.row)"
            v-hasPermi="['checkup:project:update']"
          >
            编辑
          </el-button>
          <el-button
            v-if="scope.row.can_activate"
            link
            type="success"
            @click="handleActivate(scope.row)"
            v-hasPermi="['checkup:project:manage']"
          >
            启动
          </el-button>
          <el-button
            v-if="scope.row.status !== 'archived'"
            link
            type="danger"
            @click="handleArchive(scope.row)"
            v-hasPermi="['checkup:project:manage']"
          >
            归档
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    <Pagination
      :total="total"
      v-model:page="queryParams.pageNo"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />
  </ContentWrap>

  <Dialog v-model="formVisible" :title="formTitle" width="760">
    <el-form ref="formRef" v-loading="formLoading" :model="formData" :rules="rules" label-width="96px">
      <el-row :gutter="12">
        <el-col :span="12">
          <el-form-item label="医院名称" prop="hospital_name">
            <el-input v-model="formData.hospital_name" maxlength="80" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="医院级别" prop="hospital_level">
            <el-select v-model="formData.hospital_level" class="w-1/1">
              <el-option v-for="level in meta.hospital_levels" :key="level" :label="level" :value="level" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="负责人" prop="owner">
            <el-input v-model="formData.owner" maxlength="40" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="数据模式" prop="data_mode">
            <el-select v-model="formData.data_mode" class="w-1/1">
              <el-option
                v-for="mode in meta.data_modes"
                :key="mode.value"
                :label="mode.label"
                :value="mode.value"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="开始日期" prop="start_date">
            <el-date-picker
              v-model="formData.start_date"
              type="date"
              value-format="YYYY-MM-DD"
              class="w-1/1"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="结束日期" prop="end_date">
            <el-date-picker
              v-model="formData.end_date"
              type="date"
              value-format="YYYY-MM-DD"
              class="w-1/1"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="核心表数量" prop="table_budget">
            <el-input-number v-model="formData.table_budget" :min="1" :max="500" class="w-1/1" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="规则目录">
            <el-input :model-value="`${meta.catalog_version} · 20 条通用 + 12 条病案/医保`" disabled />
          </el-form-item>
        </el-col>
        <el-col :span="24">
          <el-form-item label="体检范围" prop="systems">
            <el-checkbox-group v-model="formData.systems" class="checkup-systems">
              <el-checkbox
                v-for="system in meta.systems"
                :key="system.code"
                :value="system.code"
                border
              >
                {{ system.code }} · {{ system.name }}
              </el-checkbox>
            </el-checkbox-group>
            <div class="checkup-hint">
              已选 {{ formData.systems.length }} 个系统；标准范围 ≤ {{ meta.scope_limits.max_systems }} 个。
            </div>
          </el-form-item>
        </el-col>
        <el-col :span="24">
          <el-form-item label="备注">
            <el-input v-model="formData.notes" type="textarea" :rows="2" maxlength="500" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>
    <template #footer>
      <el-button :disabled="formLoading" type="primary" @click="submitForm">确 定</el-button>
      <el-button @click="formVisible = false">取 消</el-button>
    </template>
  </Dialog>

  <el-drawer v-model="detailVisible" title="体检项目详情" size="680px">
    <div v-loading="detailLoading">
      <template v-if="detail">
        <div class="checkup-detail-head">
          <div>
            <h2>{{ detail.hospital_name }}</h2>
            <div class="checkup-code">{{ detail.id }} · {{ detail.hospital_level }} · {{ detail.owner }}</div>
          </div>
          <el-tag :type="statusType(detail.status)">{{ statusLabel(detail.status) }}</el-tag>
        </div>

        <el-descriptions :column="2" border class="mt-12px">
          <el-descriptions-item label="交付周期">
            {{ detail.start_date }} → {{ detail.end_date }}
          </el-descriptions-item>
          <el-descriptions-item label="数据模式">{{ detail.data_mode_label }}</el-descriptions-item>
          <el-descriptions-item label="核心表预算">{{ detail.scope.table_budget }} 张</el-descriptions-item>
          <el-descriptions-item label="规则目录">{{ detail.scope.catalog_version }}</el-descriptions-item>
        </el-descriptions>

        <div class="checkup-section-title">范围快照</div>
        <el-tag
          v-for="system in detail.scope.systems"
          :key="system.code"
          class="mr-6px mb-6px"
        >
          {{ system.code }} · {{ system.name }}
        </el-tag>

        <el-alert
          v-if="detail.warnings.length"
          class="mt-12px"
          type="warning"
          :closable="false"
          title="范围超出体检包标准"
        >
          <div v-for="warning in detail.warnings" :key="warning.code">{{ warning.message }}</div>
        </el-alert>

        <div class="checkup-section-title">下一步</div>
        <el-alert type="info" :closable="false" :title="detail.next_step" />

        <div class="checkup-section-title">AI 状态</div>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="最近会话">
            {{ agentStatus ? formatDateTime(agentStatus.last_session_at) : '暂无' }}
          </el-descriptions-item>
          <el-descriptions-item label="待人工确认">
            <el-tag :type="agentStatus?.pending_confirmations ? 'warning' : 'info'" size="small">
              {{ agentStatus?.pending_confirmations || 0 }} 条
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="最近建议" :span="2">
            {{ agentStatus?.last_suggestion || '暂无 AI 建议' }}
          </el-descriptions-item>
        </el-descriptions>
        <el-button class="mt-8px" size="small" type="primary" plain @click="openAgent">
          <Icon icon="ep:magic-stick" class="mr-4px" />打开 AI 接入
        </el-button>

        <div class="checkup-section-title">审计日志</div>
        <el-timeline>
          <el-timeline-item
            v-for="event in audit"
            :key="event.id"
            :timestamp="formatDateTime(event.created_at)"
          >
            <strong>{{ actionLabel(event.action) }}</strong> · {{ event.actor }}
            <div v-if="event.detail.changed" class="checkup-muted">
              修改：{{ event.detail.changed.join('、') }}
            </div>
          </el-timeline-item>
        </el-timeline>
      </template>
    </div>
    <template #footer>
      <el-button
        v-if="detail?.can_activate"
        type="primary"
        @click="handleActivate(detail)"
        v-hasPermi="['checkup:project:manage']"
      >
        启动项目
      </el-button>
      <el-button @click="detailVisible = false">关闭</el-button>
    </template>
  </el-drawer>
</template>

<script lang="ts" setup>
import * as CheckupApi from '@/api/checkup/project'
import * as AgentApi from '@/api/checkup/agent'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'

defineOptions({ name: 'CheckupProject' })
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const list = ref<CheckupApi.CheckupProject[]>([])
const total = ref(0)
const stats = ref<Record<string, number>>({})
const meta = ref<CheckupApi.CheckupMeta>({
  catalog_version: 'v0.1',
  hospital_levels: [],
  data_modes: [],
  systems: [],
  scope_limits: { max_systems: 5, min_tables: 50, max_tables: 100, max_days: 14 }
})

const queryParams = reactive({
  pageNo: 1,
  pageSize: 10,
  q: '',
  status: ''
})

const getList = async () => {
  loading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({
      q: queryParams.q || undefined,
      status: queryParams.status || undefined,
      limit: queryParams.pageSize,
      offset: (queryParams.pageNo - 1) * queryParams.pageSize
    })
    list.value = data.items
    total.value = data.total
    stats.value = data.stats
  } finally {
    loading.value = false
  }
}

const handleQuery = () => {
  queryParams.pageNo = 1
  getList()
}

const resetQuery = () => {
  queryParams.q = ''
  queryParams.status = ''
  handleQuery()
}

const STATUS_LABELS: Record<string, string> = {
  draft: '待启动',
  active: '进行中',
  archived: '已归档'
}

const STATUS_TYPES: Record<string, string> = {
  draft: 'warning',
  active: 'success',
  archived: 'info'
}

const ACTION_LABELS: Record<string, string> = {
  'project.created': '创建项目',
  'project.updated': '修改项目',
  'project.activated': '启动项目',
  'project.archived': '归档项目'
}

const statusLabel = (status: string) => STATUS_LABELS[status] || status

const statusType = (status: string) => (STATUS_TYPES[status] || 'info') as any

const formatDateTime = (value?: string) => (value ? value.replace('T', ' ').slice(0, 16) : '—')

const actionLabel = (action: string) => ACTION_LABELS[action] || action

const formVisible = ref(false)
const formTitle = ref('新建体检项目')
const formLoading = ref(false)
const formType = ref<'create' | 'update'>('create')
const formRef = ref()
const formData = ref<any>({
  id: undefined,
  hospital_name: '',
  hospital_level: '三级甲等',
  owner: '',
  start_date: '',
  end_date: '',
  data_mode: 'mixed',
  systems: ['HIS', 'EMR', 'LIS', 'HDR', 'PACS'],
  table_budget: 80,
  notes: ''
})

const rules = {
  hospital_name: [{ required: true, message: '请填写医院名称', trigger: 'blur' }],
  hospital_level: [{ required: true, message: '请选择医院级别', trigger: 'change' }],
  owner: [{ required: true, message: '请填写负责人', trigger: 'blur' }],
  start_date: [{ required: true, message: '请选择开始日期', trigger: 'change' }],
  end_date: [{ required: true, message: '请选择结束日期', trigger: 'change' }],
  data_mode: [{ required: true, message: '请选择数据模式', trigger: 'change' }],
  systems: [{ required: true, message: '至少选择一个系统', trigger: 'change' }],
  table_budget: [{ required: true, message: '请填写核心表数量', trigger: 'change' }]
}

const openForm = (row?: CheckupApi.CheckupProject) => {
  formVisible.value = true
  formType.value = row ? 'update' : 'create'
  formTitle.value = row ? '编辑体检项目' : '新建体检项目'
  if (row) {
    formData.value = {
      id: row.id,
      hospital_name: row.hospital_name,
      hospital_level: row.hospital_level,
      owner: row.owner,
      start_date: row.start_date,
      end_date: row.end_date,
      data_mode: row.data_mode,
      systems: row.scope.systems.map((system) => system.code),
      table_budget: row.scope.table_budget,
      notes: row.notes
    }
  } else {
    formData.value = {
      id: undefined,
      hospital_name: '',
      hospital_level: meta.value.hospital_levels[0] || '三级甲等',
      owner: '',
      start_date: '',
      end_date: '',
      data_mode: 'mixed',
      systems: ['HIS', 'EMR', 'LIS', 'HDR', 'PACS'],
      table_budget: 80,
      notes: ''
    }
  }
}

const submitForm = async () => {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  formLoading.value = true
  try {
    if (formType.value === 'create') {
      await CheckupApi.createCheckupProject(formData.value)
      ElMessage.success('项目已创建')
    } else {
      await CheckupApi.updateCheckupProject(formData.value)
      ElMessage.success('项目已更新')
    }
    formVisible.value = false
    await getList()
  } finally {
    formLoading.value = false
  }
}

const detailVisible = ref(false)
const detailLoading = ref(false)
const detail = ref<CheckupApi.CheckupProject>()
const audit = ref<CheckupApi.CheckupAuditEvent[]>([])
const agentStatus = ref<AgentApi.AgentProjectStatus>()

const openDetail = async (row: CheckupApi.CheckupProject) => {
  detailVisible.value = true
  detailLoading.value = true
  try {
    detail.value = await CheckupApi.getCheckupProject(row.id)
    audit.value = (await CheckupApi.getCheckupProjectAudit(row.id)).items
    try {
      agentStatus.value = await AgentApi.getAgentProjectStatus(row.id)
    } catch {
      agentStatus.value = undefined
    }
  } finally {
    detailLoading.value = false
  }
}

const openAgent = () => {
  if (!detail.value) return
  router.push({ path: '/checkup/agent', query: { projectId: detail.value.id } })
}

const handleActivate = async (row: CheckupApi.CheckupProject) => {
  const warningText = row.warnings.length
    ? `当前范围有 ${row.warnings.length} 条提示。确认按现有范围启动？`
    : '启动后范围会冻结，只能修改负责人、结束日期和备注。确认启动？'
  try {
    await ElMessageBox.confirm(warningText, '启动体检项目', { type: 'warning' })
    await CheckupApi.activateCheckupProject({
      id: row.id,
      acknowledge_warnings: row.warnings.length > 0
    })
    ElMessage.success('项目已启动')
    detailVisible.value = false
    await getList()
  } catch {}
}

const handleArchive = async (row: CheckupApi.CheckupProject) => {
  try {
    await ElMessageBox.confirm('归档后项目只读，确认归档？', '归档体检项目', { type: 'warning' })
    await CheckupApi.archiveCheckupProject(row.id)
    ElMessage.success('项目已归档')
    await getList()
  } catch {}
}

onMounted(async () => {
  meta.value = await CheckupApi.getCheckupMeta()
  await getList()
  const requested = typeof route.query.projectId === 'string' ? route.query.projectId : ''
  if (requested) {
    try {
      await openDetail(await CheckupApi.getCheckupProject(requested))
    } catch {
      // 链接里的项目可能已被删除
    }
  }
})
</script>

<style scoped>
.checkup-stat {
  border-color: var(--el-border-color-lighter);
}

.checkup-stat-label {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.checkup-stat-value {
  margin-top: 4px;
  font-size: 24px;
  font-weight: 600;
}

.checkup-hospital {
  font-weight: 600;
}

.checkup-code {
  color: var(--el-text-color-secondary);
  font-family: var(--el-font-family-mono, monospace);
  font-size: 11px;
}

.checkup-muted {
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.checkup-hint {
  width: 100%;
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.checkup-systems {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
  width: 100%;
}

.checkup-systems :deep(.el-checkbox) {
  margin-right: 0;
}

.checkup-section-title {
  margin: 18px 0 8px;
  font-size: 13px;
  font-weight: 600;
}

.checkup-detail-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.checkup-detail-head h2 {
  margin: 0;
  font-size: 18px;
}
</style>
