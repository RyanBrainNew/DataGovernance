<template>
  <ContentWrap>
    <el-form class="-mb-15px" :inline="true" label-width="78px">
      <el-form-item label="体检项目">
        <el-select
          v-model="projectId"
          filterable
          placeholder="选择体检项目"
          class="!w-360px"
          @change="loadReports"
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
          :loading="generating"
          :disabled="!projectId"
          v-hasPermi="['checkup:report:generate']"
          @click="handleGenerate"
        >
          <Icon icon="ep:document-add" class="mr-5px" />生成执行报告
        </el-button>
        <el-button :disabled="!projectId" @click="loadReports">刷新</el-button>
      </el-form-item>
    </el-form>
    <el-alert
      v-if="!projects.length && !projectLoading"
      class="mt-16px"
      type="warning"
      :closable="false"
      title="还没有体检项目"
      description="请先创建项目、接入数据并完成扫描。"
    />
  </ContentWrap>

  <template v-if="projectId">
    <el-row :gutter="12" class="mb-12px">
      <el-col :span="6">
        <el-card shadow="never" class="report-stat">
          <div class="report-stat-label">质量得分</div>
          <div class="report-stat-value">{{ latest?.summary.score ?? '—' }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="report-stat">
          <div class="report-stat-label">问题</div>
          <div class="report-stat-value report-danger">
            {{ latest?.summary.by_severity?.high ?? 0 }} 高 /
            {{ latest?.summary.by_severity?.medium ?? 0 }} 中
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="report-stat">
          <div class="report-stat-label">资产 / 字段</div>
          <div class="report-stat-value">
            {{ latest?.summary.assets ?? 0 }} / {{ latest?.summary.fields ?? 0 }}
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="never" class="report-stat">
          <div class="report-stat-label">规则版本</div>
          <div class="report-stat-value">{{ latest?.rule_catalog_version || '—' }}</div>
        </el-card>
      </el-col>
    </el-row>

    <ContentWrap>
      <div class="report-head">
        <div>
          <div class="report-title">执行报告</div>
          <div class="report-muted">3 页正文 + 完整问题附录，PDF 已嵌入中文字体与页码。</div>
        </div>
        <el-tag v-if="latest" :type="latest.status === 'completed' ? 'success' : 'warning'">
          {{ statusLabel(latest.status) }}
        </el-tag>
      </div>
      <el-table v-loading="loading" :data="reports" row-key="id" class="mt-12px">
        <el-table-column label="报告编号" prop="id" min-width="170" />
        <el-table-column label="扫描编号" prop="scan_id" min-width="170" />
        <el-table-column label="规则版本" prop="rule_catalog_version" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'completed' ? 'success' : 'warning'" size="small">
              {{ statusLabel(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="问题" width="90" align="center">
          <template #default="scope">{{ scope.row.summary.findings ?? '—' }}</template>
        </el-table-column>
        <el-table-column label="生成时间" width="160">
          <template #default="scope">{{ formatDateTime(scope.row.generated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="handlePreview(scope.row)">预览</el-button>
            <el-button
              link
              type="primary"
              v-hasPermi="['checkup:report:download']"
              @click="handleDownload(scope.row)"
            >
              下载 PDF
            </el-button>
            <el-button
              link
              type="primary"
              v-hasPermi="['checkup:report:delivery']"
              @click="openDelivery(scope.row)"
            >
              客户交付
            </el-button>
            <el-button
              v-if="scope.row.status === 'failed'"
              link
              type="primary"
              v-hasPermi="['checkup:report:generate']"
              @click="handleRetry(scope.row)"
            >
              重新生成
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !reports.length" description="还没有报告，请先执行扫描后生成" />
    </ContentWrap>
  </template>

  <el-dialog v-model="deliveryVisible" title="客户只读交付" width="640px">
    <div v-loading="deliveryLoading">
      <template v-if="delivery">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="交付编号">{{ delivery.id }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="delivery.status === 'confirmed' ? 'success' : 'warning'" size="small">
              {{ delivery.status === 'confirmed' ? '客户已确认' : '待客户确认' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="报告">{{ delivery.report_id }}</el-descriptions-item>
          <el-descriptions-item label="确认人">
            {{ delivery.customer_name || '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="确认时间">
            {{ delivery.confirmed_at ? formatDateTime(delivery.confirmed_at) : '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="备注">{{ delivery.note || '—' }}</el-descriptions-item>
        </el-descriptions>
        <div class="report-muted" style="margin: 14px 0 6px">
          客户打开链接可查看与内部一致的报告、下载 PDF，并确认收到；不能编辑、配置或查看原始数据。
        </div>
        <el-input :model-value="deliveryLink" readonly>
          <template #append>
            <el-button @click="copyDeliveryLink">复制链接</el-button>
          </template>
        </el-input>
      </template>
    </div>
    <template #footer>
      <el-button @click="deliveryVisible = false">关闭</el-button>
      <el-button type="primary" @click="openReadOnlyPage">打开只读页</el-button>
    </template>
  </el-dialog>
</template>

<script lang="ts" setup>
import * as CheckupApi from '@/api/checkup/project'
import * as ReportApi from '@/api/checkup/report'
import { ElMessage } from 'element-plus'
import { useRoute } from 'vue-router'

defineOptions({ name: 'CheckupReport' })
const route = useRoute()

const projectLoading = ref(false)
const projects = ref<CheckupApi.CheckupProject[]>([])
const projectId = ref('')
const loading = ref(false)
const generating = ref(false)
const reports = ref<ReportApi.CheckupReport[]>([])
const latest = computed(() => reports.value[0])
const deliveryVisible = ref(false)
const deliveryLoading = ref(false)
const delivery = ref<ReportApi.CheckupDelivery>()
const deliveryLink = computed(() => delivery.value?.read_only_url || '')

const statusLabel = (value: string) =>
  ({ completed: '已完成', generating: '生成中', failed: '失败' })[value] || value
const formatDateTime = (value?: string) => (value ? value.replace('T', ' ').slice(0, 16) : '—')

const loadProjects = async () => {
  projectLoading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({ limit: 100, offset: 0 })
    projects.value = data.items
    const requested = typeof route.query.projectId === 'string' ? route.query.projectId : ''
    if (!projectId.value && requested && data.items.some((item) => item.id === requested)) {
      projectId.value = requested
      await loadReports()
    } else if (!projectId.value && data.items.length) {
      projectId.value = data.items[0].id
      await loadReports()
    }
  } finally {
    projectLoading.value = false
  }
}

const loadReports = async () => {
  if (!projectId.value) return
  loading.value = true
  try {
    const data = await ReportApi.getCheckupReportList({ projectId: projectId.value, limit: 50 })
    reports.value = data.items
  } catch (error) {
    ElMessage.error('报告列表加载失败')
  } finally {
    loading.value = false
  }
}

const handleGenerate = async () => {
  if (!projectId.value) return
  generating.value = true
  try {
    const report = await ReportApi.generateCheckupReport({ project_id: projectId.value })
    ElMessage.success(`报告已生成：${report.id}`)
    await loadReports()
  } catch (error) {
    ElMessage.error('报告生成失败，请确认扫描已完成')
  } finally {
    generating.value = false
  }
}

const handleRetry = async (row: ReportApi.CheckupReport) => {
  try {
    const report = await ReportApi.retryCheckupReport(projectId.value, row.id)
    ElMessage.success(`报告已重新生成：${report.id}`)
    await loadReports()
  } catch (error) {
    ElMessage.error('报告重新生成失败')
  }
}

const handlePreview = async (row: ReportApi.CheckupReport) => {
  try {
    const html = await ReportApi.getCheckupReportHtml(projectId.value, row.id)
    const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }))
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  } catch (error) {
    ElMessage.error('报告预览加载失败')
  }
}

const handleDownload = async (row: ReportApi.CheckupReport) => {
  try {
    const response: any = await ReportApi.downloadCheckupReportPdf(projectId.value, row.id)
    const blob = response.data || response
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${row.id}.pdf`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
  } catch (error) {
    ElMessage.error('报告下载失败')
  }
}

const openDelivery = async (row: ReportApi.CheckupReport) => {
  deliveryVisible.value = true
  deliveryLoading.value = true
  try {
    delivery.value = await ReportApi.createCheckupDelivery(projectId.value, row.id)
  } catch (error) {
    ElMessage.error('客户交付链接创建失败')
  } finally {
    deliveryLoading.value = false
  }
}

const copyDeliveryLink = async () => {
  if (!deliveryLink.value) return
  await navigator.clipboard.writeText(deliveryLink.value)
  ElMessage.success('链接已复制')
}

const openReadOnlyPage = () => {
  if (deliveryLink.value) {
    window.open(deliveryLink.value, '_blank')
  }
}

onMounted(loadProjects)
</script>

<style scoped>
.report-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.report-title {
  color: var(--el-text-color-primary);
  font-size: 17px;
  font-weight: 600;
}

.report-muted {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.report-stat {
  border-color: var(--el-border-color-lighter);
}

.report-stat-label {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.report-stat-value {
  margin-top: 4px;
  font-size: 22px;
  font-weight: 600;
}

.report-danger {
  color: var(--el-color-danger);
}
</style>
