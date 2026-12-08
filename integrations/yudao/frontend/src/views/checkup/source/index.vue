<template>
  <ContentWrap>
    <el-form class="-mb-15px" :model="query" :inline="true" label-width="78px">
      <el-form-item label="体检项目">
        <el-select
          v-model="query.projectId"
          filterable
          placeholder="选择进行中的项目"
          class="!w-340px"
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
      <el-form-item label="数据源">
        <el-input
          v-model="query.q"
          placeholder="名称、路径、系统"
          clearable
          class="!w-220px"
          @keyup.enter="loadSources"
        />
      </el-form-item>
      <el-form-item>
        <el-button @click="loadSources"><Icon icon="ep:search" class="mr-5px" />查询</el-button>
        <el-button type="primary" plain :disabled="!query.projectId" @click="openSourceForm">
          <Icon icon="ep:plus" class="mr-5px" />登记数据源
        </el-button>
      </el-form-item>
    </el-form>

    <el-alert
      v-if="!projects.length && !projectLoading"
      class="mt-16px"
      type="warning"
      :closable="false"
      title="还没有进行中的体检项目"
      description="请先在“体检项目”中创建并启动项目，再接入数据源。"
    />
  </ContentWrap>

  <template v-if="query.projectId">
    <ContentWrap>
      <div class="source-head">
        <div>
          <div class="source-title">数据源</div>
          <div class="source-muted">文件、目录和 SFTP 优先；预览只展示脱敏值，不保存原始样例。</div>
        </div>
        <div class="source-stats">
          <span>{{ sources.length }} 个数据源</span>
          <span>{{ assetStats.rows || 0 }} 行</span>
          <span>{{ assetStats.fields || 0 }} 字段</span>
        </div>
      </div>

      <el-table v-loading="sourceLoading" :data="sources" row-key="id" class="mt-12px">
        <el-table-column label="数据源" min-width="220">
          <template #default="scope">
            <div class="source-name">{{ scope.row.name }}</div>
            <div class="source-muted">{{ scope.row.path }}</div>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="110">
          <template #default="scope">
            <el-tag size="small" effect="plain">{{ scope.row.source_type_label }}</el-tag>
            <span v-if="scope.row.system" class="source-system">{{ scope.row.system }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="scope">
            <el-tag :type="sourceStatusType(scope.row.status)">{{ scope.row.status_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="资产" width="90" align="center">
          <template #default="scope">{{ scope.row.asset_count }}</template>
        </el-table-column>
        <el-table-column label="最近错误" min-width="180">
          <template #default="scope">
            <span v-if="scope.row.last_error" class="source-error">{{ scope.row.last_error }}</span>
            <span v-else class="source-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="scope">
            <el-button
              v-if="scope.row.access_mode === 'database'"
              link
              type="primary"
              @click="handleTest(scope.row)"
            >
              测试
            </el-button>
            <el-button link type="primary" @click="handlePreview(scope.row)">预览</el-button>
            <el-button link type="primary" @click="loadAssets(scope.row.id)">查看资产</el-button>
          </template>
        </el-table-column>
      </el-table>
    </ContentWrap>

    <ContentWrap>
      <div class="source-head">
        <div>
          <div class="source-title">资产地图</div>
          <div class="source-muted">确认后的表/文件资产，字段和敏感级别可下钻查看。</div>
        </div>
        <el-input
          v-model="assetQuery.q"
          placeholder="搜索资产"
          clearable
          class="!w-220px"
          @keyup.enter="handleAssetQuery"
        />
      </div>
      <el-form class="mt-8px" :model="assetQuery" :inline="true" label-width="68px">
        <el-form-item label="业务域">
          <el-select v-model="assetQuery.domain" clearable placeholder="全部" class="!w-160px">
            <el-option v-for="domain in domains" :key="domain" :label="domain" :value="domain" />
          </el-select>
        </el-form-item>
        <el-form-item label="敏感级别">
          <el-select v-model="assetQuery.sensitivityLevel" clearable placeholder="全部" class="!w-130px">
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="handleAssetQuery">筛选</el-button>
          <el-button @click="resetAssetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="assetLoading" :data="assets" row-key="id">
        <el-table-column label="资产" min-width="240">
          <template #default="scope">
            <div class="source-name">{{ scope.row.business_name }}</div>
            <div class="source-muted">{{ scope.row.technical_name }} · {{ scope.row.source_name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="业务域" prop="domain" width="130" />
        <el-table-column label="规模" width="130">
          <template #default="scope">
            {{ scope.row.row_count }} 行 / {{ scope.row.field_count }} 字段
          </template>
        </el-table-column>
        <el-table-column label="敏感级别" width="110">
          <template #default="scope">
            <el-tag :type="sensitivityType(scope.row.sensitivity_level)" size="small">
              {{ sensitivityLabel(scope.row.sensitivity_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="150">
          <template #default="scope">{{ formatDateTime(scope.row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="openAssetDetail(scope.row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <Pagination
        :total="assetTotal"
        v-model:page="assetQuery.pageNo"
        v-model:limit="assetQuery.pageSize"
        @pagination="loadAssets"
      />
    </ContentWrap>
  </template>

  <Dialog v-model="sourceVisible" title="登记数据源" width="760">
    <el-form ref="sourceFormRef" v-loading="sourceFormLoading" :model="sourceForm" :rules="sourceRules" label-width="112px">
      <el-row :gutter="12">
        <el-col :span="12">
          <el-form-item label="数据源名称" prop="name">
            <el-input v-model="sourceForm.name" placeholder="例如 HIS 脱敏导出" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="所属系统">
            <el-select v-model="sourceForm.system" clearable class="w-1/1">
              <el-option v-for="system in systems" :key="system.code" :label="`${system.code} · ${system.name}`" :value="system.code" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="接入类型" prop="source_type">
            <el-select v-model="sourceForm.source_type" class="w-1/1">
              <el-option label="单文件" value="file" />
              <el-option label="目录" value="directory" />
              <el-option label="SFTP" value="sftp" />
              <el-option label="数据库" value="database" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="负责人">
            <el-input v-model="sourceForm.owner" placeholder="数据工程师" />
          </el-form-item>
        </el-col>
        <el-col :span="12" v-if="sourceForm.source_type === 'database'">
          <el-form-item label="数据库类型" prop="db_type">
            <el-select v-model="sourceForm.db_type" class="w-1/1">
              <el-option label="SQLite" value="sqlite" />
              <el-option label="MySQL" value="mysql" />
              <el-option label="PostgreSQL" value="postgresql" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="24" v-if="sourceForm.source_type !== 'database' || sourceForm.db_type === 'sqlite'">
          <el-form-item :label="sourceForm.source_type === 'database' ? 'SQLite 文件' : '路径'" prop="path">
            <el-input v-model="sourceForm.path" placeholder="C:\\hospital-export\\csv 或 /data/export" />
            <div class="source-hint">文件/目录填本机路径；SFTP 填远端路径。服务不会保存密码。</div>
          </el-form-item>
        </el-col>
        <template v-if="sourceForm.source_type === 'database' && sourceForm.db_type !== 'sqlite' && sourceForm.db_type">
          <el-col :span="12">
            <el-form-item label="数据库主机" prop="db_host">
              <el-input v-model="sourceForm.db_host" placeholder="127.0.0.1" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="端口">
              <el-input-number v-model="sourceForm.db_port" :min="0" :max="65535" class="w-1/1" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数据库名" prop="db_name">
              <el-input v-model="sourceForm.db_name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="只读用户名" prop="db_username">
              <el-input v-model="sourceForm.db_username" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="凭证环境变量">
              <el-input v-model="sourceForm.credential_env" placeholder="例如 CHECKUP_DB_PASSWORD" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="连接密码">
              <el-input
                v-model="sourceForm.credential_secret"
                type="password"
                show-password
                placeholder="可选，加密保存；留空则使用环境变量"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="SSL 模式">
              <el-input v-model="sourceForm.db_ssl_mode" placeholder="可选，例如 require" />
            </el-form-item>
          </el-col>
        </template>
        <template v-if="sourceForm.source_type === 'sftp'">
          <el-col :span="12">
            <el-form-item label="SFTP 主机" prop="sftp_host">
              <el-input v-model="sourceForm.sftp_host" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="端口">
              <el-input-number v-model="sourceForm.sftp_port" :min="1" :max="65535" class="w-1/1" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="用户名" prop="sftp_username">
              <el-input v-model="sourceForm.sftp_username" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="凭证环境变量">
              <el-input v-model="sourceForm.credential_env" placeholder="例如 CHECKUP_SFTP_PASSWORD" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="连接密码">
              <el-input
                v-model="sourceForm.credential_secret"
                type="password"
                show-password
                placeholder="可选，加密保存；留空则使用环境变量"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="私钥路径">
              <el-input v-model="sourceForm.private_key_path" placeholder="可选；优先使用环境变量凭证" />
            </el-form-item>
          </el-col>
        </template>
      </el-row>
    </el-form>
    <template #footer>
      <el-button :disabled="sourceFormLoading" type="primary" @click="submitSource">登记并预览</el-button>
      <el-button @click="sourceVisible = false">取消</el-button>
    </template>
  </Dialog>

  <el-drawer v-model="previewVisible" title="数据预览与确认" size="86%">
    <div v-loading="previewLoading">
      <template v-if="preview">
        <el-alert
          v-if="preview.errors.length"
          type="warning"
          :closable="false"
          title="部分文件读取失败，其他文件仍可继续确认"
          class="mb-12px"
        >
          <div v-for="error in preview.errors" :key="error.file">
            {{ error.file }}：{{ error.message }}
          </div>
        </el-alert>
        <div class="preview-toolbar">
          <div>
            <strong>{{ preview.items.length }}</strong> 个文件 / 工作表，
            预览令牌有效至 {{ formatDateTime(preview.expires_at) }}
          </div>
          <el-button type="primary" @click="confirmPreview" v-hasPermi="['checkup:source:manage']">
            确认并生成资产
          </el-button>
        </div>
        <el-collapse v-model="openPreviewItems">
          <el-collapse-item
            v-for="item in preview.items"
            :key="`${item.relative_path}:${item.sheet_name}`"
            :name="`${item.relative_path}:${item.sheet_name}`"
          >
            <template #title>
              <div class="preview-title">
                <strong>{{ item.display_name }}</strong>
                <el-tag size="small" effect="plain">{{ item.encoding }}</el-tag>
                <span class="source-muted">{{ item.row_count }} 行 · {{ item.field_count }} 字段</span>
                <el-tag v-if="item.asset_suggestion.needs_review" type="warning" size="small">待确认</el-tag>
              </div>
            </template>
            <div class="preview-actions">
              <el-button link type="primary" @click="suggestMapping(item)">建议字段映射</el-button>
              <span class="source-muted">
                建议资产：{{ item.asset_suggestion.business_name }} / {{ item.asset_suggestion.domain }}
              </span>
            </div>
            <el-alert
              v-for="warning in item.warnings"
              :key="warning"
              type="warning"
              :closable="false"
              :title="warning"
              class="mb-8px"
            />
            <el-table :data="item.fields" size="small" class="mb-12px">
              <el-table-column label="字段" prop="name" min-width="140" />
              <el-table-column label="类型" prop="data_type" width="90" />
              <el-table-column label="敏感" width="90">
                <template #default="scope">
                  <el-tag :type="sensitivityType(scope.row.sensitivity_level)" size="small">
                    {{ sensitivityLabel(scope.row.sensitivity_level) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="空值率" width="90">
                <template #default="scope">{{ Math.round(scope.row.null_rate * 100) }}%</template>
              </el-table-column>
              <el-table-column label="脱敏样例" prop="sample_masked" min-width="150" />
            </el-table>
            <el-table :data="item.rows.slice(0, 5)" size="small" border>
              <el-table-column
                v-for="field in item.fields"
                :key="field.name"
                :prop="field.name"
                :label="field.name"
                min-width="120"
                show-overflow-tooltip
              />
            </el-table>
          </el-collapse-item>
        </el-collapse>
      </template>
    </div>
  </el-drawer>

  <el-drawer v-model="assetDetailVisible" title="资产详情" size="680px">
    <div v-loading="assetDetailLoading">
      <template v-if="assetDetail">
        <h2 class="source-title">{{ assetDetail.business_name }}</h2>
        <div class="source-muted">
          {{ assetDetail.technical_name }} · {{ assetDetail.source_name }} · {{ assetDetail.domain }}
        </div>
        <el-descriptions :column="2" border class="mt-12px">
          <el-descriptions-item label="行数">{{ assetDetail.row_count }}</el-descriptions-item>
          <el-descriptions-item label="字段数">{{ assetDetail.field_count }}</el-descriptions-item>
          <el-descriptions-item label="敏感级别">
            {{ sensitivityLabel(assetDetail.sensitivity_level) }}
          </el-descriptions-item>
          <el-descriptions-item label="来源文件">
            {{ assetDetail.relative_path }}{{ assetDetail.sheet_name ? ` / ${assetDetail.sheet_name}` : '' }}
          </el-descriptions-item>
        </el-descriptions>
        <div class="source-section-title">字段清单</div>
        <el-table :data="assetDetail.fields" size="small">
          <el-table-column label="字段" prop="name" min-width="150" />
          <el-table-column label="类型" prop="data_type" width="90" />
          <el-table-column label="敏感" width="90">
            <template #default="scope">
              <el-tag :type="sensitivityType(scope.row.sensitivity_level)" size="small">
                {{ sensitivityLabel(scope.row.sensitivity_level) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="脱敏样例" prop="sample_masked" min-width="160" />
        </el-table>
      </template>
    </div>
  </el-drawer>
</template>

<script lang="ts" setup>
import * as CheckupApi from '@/api/checkup/project'
import * as SourceApi from '@/api/checkup/source'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute } from 'vue-router'

defineOptions({ name: 'CheckupSource' })
const route = useRoute()

const projectLoading = ref(false)
const projects = ref<CheckupApi.CheckupProject[]>([])
const systems = ref<CheckupApi.CheckupSystem[]>([])
const query = reactive({ projectId: '', q: '' })

const sourceLoading = ref(false)
const sources = ref<SourceApi.CheckupSource[]>([])
const sourceVisible = ref(false)
const sourceFormLoading = ref(false)
const sourceFormRef = ref()
const previewVisible = ref(false)
const previewLoading = ref(false)
const preview = ref<SourceApi.CheckupPreviewResponse>()
const openPreviewItems = ref<string[]>([])

const emptySourceForm = () => ({
  name: '',
  system: '',
  source_type: 'directory',
  path: '',
  owner: '',
  sftp_host: '',
  sftp_port: 22,
  sftp_username: '',
  credential_env: '',
  credential_secret: '',
  private_key_path: '',
  db_type: '',
  db_host: '',
  db_port: 0,
  db_name: '',
  db_username: '',
  db_ssl_mode: ''
})

const sourceForm = ref<any>(emptySourceForm())

const sourceRules = computed(() => {
  const rules: Record<string, any[]> = {
    name: [{ required: true, message: '请填写数据源名称', trigger: 'blur' }],
    source_type: [{ required: true, message: '请选择接入类型', trigger: 'change' }]
  }
  const form = sourceForm.value
  if (form.source_type === 'sftp') {
    rules.path = [{ required: true, message: '请填写 SFTP 路径', trigger: 'blur' }]
    rules.sftp_host = [{ required: true, message: '请填写 SFTP 主机', trigger: 'blur' }]
    rules.sftp_username = [{ required: true, message: '请填写 SFTP 用户名', trigger: 'blur' }]
  } else if (form.source_type === 'database') {
    rules.db_type = [{ required: true, message: '请选择数据库类型', trigger: 'change' }]
    if (form.db_type === 'sqlite') {
      rules.path = [{ required: true, message: '请填写 SQLite 文件路径', trigger: 'blur' }]
    } else if (form.db_type) {
      rules.db_host = [{ required: true, message: '请填写数据库主机', trigger: 'blur' }]
      rules.db_name = [{ required: true, message: '请填写数据库名', trigger: 'blur' }]
      rules.db_username = [{ required: true, message: '请填写只读用户名', trigger: 'blur' }]
    }
  } else {
    rules.path = [{ required: true, message: '请填写路径', trigger: 'blur' }]
  }
  return rules
})

const assetLoading = ref(false)
const assets = ref<SourceApi.CheckupAsset[]>([])
const assetTotal = ref(0)
const assetStats = ref<Record<string, number>>({})
const domains = ref<string[]>([])
const assetQuery = reactive({
  pageNo: 1,
  pageSize: 10,
  q: '',
  sourceId: '',
  domain: '',
  sensitivityLevel: ''
})
const assetDetailVisible = ref(false)
const assetDetailLoading = ref(false)
const assetDetail = ref<SourceApi.CheckupAssetDetail>()

const loadProjects = async () => {
  projectLoading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({ status: 'active', limit: 100, offset: 0 })
    projects.value = data.items
    const requested = typeof route.query.projectId === 'string' ? route.query.projectId : ''
    if (!query.projectId && requested && data.items.some((item) => item.id === requested)) {
      query.projectId = requested
    } else if (!query.projectId && data.items.length) {
      query.projectId = data.items[0].id
    }
  } finally {
    projectLoading.value = false
  }
}

const loadMeta = async () => {
  const meta = await CheckupApi.getCheckupMeta()
  systems.value = meta.systems
}

const loadSources = async () => {
  if (!query.projectId) return
  sourceLoading.value = true
  try {
    const data = await SourceApi.getCheckupSourceList({
      projectId: query.projectId,
      q: query.q || undefined,
      limit: 100,
      offset: 0
    })
    sources.value = data.items
  } finally {
    sourceLoading.value = false
  }
}

const loadAssets = async (sourceId = '') => {
  if (!query.projectId) return
  if (sourceId) {
    assetQuery.sourceId = sourceId
    assetQuery.pageNo = 1
  }
  assetLoading.value = true
  try {
    const data = await SourceApi.getCheckupAssetList({
      projectId: query.projectId,
      q: assetQuery.q || undefined,
      sourceId: assetQuery.sourceId || undefined,
      domain: assetQuery.domain || undefined,
      sensitivityLevel: assetQuery.sensitivityLevel || undefined,
      limit: assetQuery.pageSize,
      offset: (assetQuery.pageNo - 1) * assetQuery.pageSize
    })
    assets.value = data.items
    assetTotal.value = data.total
    assetStats.value = data.stats
    domains.value = Array.from(new Set(data.items.map((item) => item.domain).filter(Boolean))).sort()
  } finally {
    assetLoading.value = false
  }
}

const handleProjectChange = async () => {
  assetQuery.sourceId = ''
  await Promise.all([loadSources(), loadAssets()])
}

const handleAssetQuery = () => {
  assetQuery.pageNo = 1
  loadAssets()
}

const resetAssetQuery = () => {
  assetQuery.q = ''
  assetQuery.sourceId = ''
  assetQuery.domain = ''
  assetQuery.sensitivityLevel = ''
  handleAssetQuery()
}

const openSourceForm = () => {
  sourceForm.value = emptySourceForm()
  sourceVisible.value = true
}

const submitSource = async () => {
  try {
    await sourceFormRef.value?.validate()
  } catch {
    return
  }
  sourceFormLoading.value = true
  try {
    const source = await SourceApi.createCheckupSource({
      ...sourceForm.value,
      project_id: query.projectId
    })
    ElMessage.success('数据源已登记')
    sourceVisible.value = false
    await loadSources()
    await handlePreview(source)
  } finally {
    sourceFormLoading.value = false
  }
}

const handleTest = async (row: SourceApi.CheckupSource) => {
  const result = await SourceApi.testCheckupSource({
    project_id: query.projectId,
    source_id: row.id
  })
  ElMessage.success(
    `${result.message} · ${result.version || '—'} · ${result.latency_ms ?? 0}ms`
  )
}

const handlePreview = async (row: SourceApi.CheckupSource) => {
  previewVisible.value = true
  previewLoading.value = true
  preview.value = undefined
  openPreviewItems.value = []
  try {
    preview.value = await SourceApi.previewCheckupSource({
      project_id: query.projectId,
      source_id: row.id,
      limit: 20
    })
    openPreviewItems.value = preview.value.items.map(
      (item) => `${item.relative_path}:${item.sheet_name}`
    )
    await loadSources()
  } finally {
    previewLoading.value = false
  }
}

const suggestMapping = async (item: SourceApi.CheckupPreviewItem) => {
  const result = await SourceApi.suggestCheckupMapping({
    project_id: query.projectId,
    source_id: preview.value?.source_id,
    relative_path: item.relative_path,
    sheet_name: item.sheet_name
  })
  const mappingByName = new Map<string, any>(
    (result.fields || []).map((field: any) => [field.name, field.mapping])
  )
  item.fields = item.fields.map((field) => {
    const mapping = mappingByName.get(field.name)
    return mapping
      ? {
          ...field,
          business_name: mapping.business_name || field.name,
          sensitivity_level: mapping.sensitivity_level || field.sensitivity_level
        }
      : field
  })
  if (result.asset_suggestion) {
    item.asset_suggestion = result.asset_suggestion
  }
  ElMessage.success('字段建议已更新，确认前仍可人工调整')
}

const confirmPreview = async () => {
  if (!preview.value) return
  try {
    await ElMessageBox.confirm(
      `将生成 ${preview.value.items.length} 个资产。确认后字段和敏感级别会写入项目，预览令牌失效。`,
      '确认生成资产',
      { type: 'warning' }
    )
    const assets = preview.value.items.map((item) => ({
      relative_path: item.relative_path,
      sheet_name: item.sheet_name,
      technical_name: item.asset_suggestion.technical_name,
      business_name: item.asset_suggestion.business_name || item.technical_name,
      domain: item.asset_suggestion.domain || '未分类',
      row_count: item.row_count,
      fields: item.fields.map((field, index) => ({
        name: field.name,
        business_name: field.business_name || field.name,
        data_type: field.data_type,
        nullable: field.nullable,
        position: index,
        sensitivity_level: field.sensitivity_level,
        null_rate: field.null_rate,
        sample_masked: field.sample_masked
      }))
    }))
    await SourceApi.confirmCheckupAssets({
      project_id: query.projectId,
      source_id: preview.value.source_id,
      preview_token: preview.value.preview_token,
      assets
    })
    ElMessage.success('资产已生成')
    previewVisible.value = false
    await Promise.all([loadSources(), loadAssets()])
  } catch {}
}

const openAssetDetail = async (row: SourceApi.CheckupAsset) => {
  assetDetailVisible.value = true
  assetDetailLoading.value = true
  try {
    assetDetail.value = await SourceApi.getCheckupAsset(query.projectId, row.id)
  } finally {
    assetDetailLoading.value = false
  }
}

const sourceStatusType = (status: string): any =>
  ({ pending: 'warning', connected: 'success', failed: 'danger' })[status] || 'info'
const sensitivityType = (level: string): any =>
  ({ high: 'danger', medium: 'warning', low: 'info' })[level] || 'info'
const sensitivityLabel = (level: string) =>
  ({ high: '高', medium: '中', low: '低' })[level] || level
const formatDateTime = (value?: string) => (value ? value.replace('T', ' ').slice(0, 16) : '—')

onMounted(async () => {
  await Promise.all([loadProjects(), loadMeta()])
  if (query.projectId) {
    await Promise.all([loadSources(), loadAssets()])
  }
})
</script>

<style scoped>
.source-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.source-title {
  color: var(--el-text-color-primary);
  font-size: 17px;
  font-weight: 600;
}

.source-name {
  color: var(--el-text-color-primary);
  font-weight: 500;
}

.source-muted {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.source-system {
  margin-left: 6px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.source-stats {
  display: flex;
  gap: 16px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.source-error {
  color: var(--el-color-danger);
  font-size: 12px;
}

.source-hint {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.source-section-title {
  margin: 18px 0 8px;
  color: var(--el-text-color-primary);
  font-size: 14px;
  font-weight: 600;
}

.preview-toolbar,
.preview-title,
.preview-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.preview-toolbar {
  justify-content: space-between;
  margin-bottom: 12px;
}

.preview-actions {
  margin-bottom: 8px;
}
</style>
