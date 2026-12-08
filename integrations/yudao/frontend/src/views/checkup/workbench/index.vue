<template>
  <div class="wb-page">
    <div class="wb-top">
      <div class="wb-brand">
        <div class="wb-kicker">CHECKUP WORKBENCH</div>
        <h1>体检工作台</h1>
        <p>看状态、接数据、跑扫描、出报告、交付客户，一屏完成。</p>
      </div>
      <div class="wb-top-actions">
        <el-select
          v-model="projectId"
          filterable
          placeholder="选择体检项目"
          class="wb-project-select"
          :loading="projectLoading"
          @change="handleProjectChange"
        >
          <el-option
            v-for="project in projects"
            :key="project.id"
            :label="`${project.hospital_name} · ${project.id}`"
            :value="project.id"
          >
            <div class="wb-option">
              <span>{{ project.hospital_name }}</span>
              <small>{{ project.id }} · {{ statusLabel(project.status) }}</small>
            </div>
          </el-option>
        </el-select>
        <el-button
          type="primary"
          size="large"
          v-hasPermi="['checkup:project:create']"
          @click="openProjectForm"
        >
          <Icon icon="ep:plus" class="mr-5px" />新建体检项目
        </el-button>
      </div>
    </div>

    <el-empty
      v-if="!projectId && !loading && !projectLoading"
      description="还没有体检项目，先新建一个项目开始体检。"
      class="wb-empty"
    >
      <el-button
        type="primary"
        v-hasPermi="['checkup:project:create']"
        @click="openProjectForm"
      >
        新建体检项目
      </el-button>
    </el-empty>

    <div v-else v-loading="loading" class="wb-body">
      <template v-if="workbench">
        <section class="wb-project-band">
          <div class="wb-project-main">
            <div class="wb-project-label">当前体检包</div>
            <div class="wb-project-title">
              {{ workbench.project.hospital_name }}
              <el-tag :type="statusType(workbench.project.status)" effect="dark" size="small">
                {{ statusLabel(workbench.project.status) }}
              </el-tag>
            </div>
            <div class="wb-project-code">
              {{ workbench.project.id }} · {{ workbench.project.data_mode_label }}
            </div>
          </div>
          <div class="wb-meta-grid">
            <div class="wb-meta-item">
              <span>医院</span>
              <strong>{{ workbench.project.hospital_name }}</strong>
            </div>
            <div class="wb-meta-item">
              <span>级别</span>
              <strong>{{ workbench.project.hospital_level }}</strong>
            </div>
            <div class="wb-meta-item">
              <span>周期</span>
              <strong>{{ workbench.project.start_date }} → {{ workbench.project.end_date }}</strong>
            </div>
            <div class="wb-meta-item">
              <span>范围</span>
              <strong>
                {{ workbench.project.scope.systems.map((item) => item.code).join(' / ') }}
                <small>· {{ workbench.project.scope.table_budget }} 张表</small>
              </strong>
            </div>
            <div class="wb-meta-item">
              <span>负责人</span>
              <strong>{{ workbench.project.owner }}</strong>
            </div>
            <div class="wb-meta-item">
              <span>状态</span>
              <strong>{{ statusLabel(workbench.project.status) }}</strong>
            </div>
          </div>
        </section>

        <section class="wb-steps">
          <div
            v-for="(step, index) in steps"
            :key="step.key"
            class="wb-step"
            :class="`is-${step.state}`"
          >
            <div class="wb-step-head">
              <div class="wb-step-index">{{ index + 1 }}</div>
              <div class="wb-step-name">{{ step.title }}</div>
              <el-tag :type="step.badgeType" size="small" effect="light">
                {{ step.stateLabel }}
              </el-tag>
            </div>
            <div class="wb-step-metrics">
              <div v-for="metric in step.metrics" :key="metric.label" class="wb-step-metric">
                <span>{{ metric.label }}</span>
                <strong>{{ metric.value }}</strong>
              </div>
            </div>
            <div class="wb-step-actions">
              <el-button
                v-if="step.action"
                :type="step.state === 'done' ? 'default' : 'primary'"
                :plain="step.state === 'done'"
                size="small"
                :loading="step.loading"
                :disabled="step.disabled"
                v-hasPermi="[step.permission]"
                @click="step.run()"
              >
                {{ step.action }}
              </el-button>
              <el-button
                v-for="extra in step.extras"
                :key="extra.label"
                link
                type="primary"
                size="small"
                :loading="extra.loading"
                :disabled="extra.disabled"
                v-hasPermi="[extra.permission]"
                @click="extra.run()"
              >
                {{ extra.label }}
              </el-button>
              <el-button link type="primary" size="small" @click="go(step.detailPath)">
                查看明细
              </el-button>
            </div>
          </div>
        </section>

        <el-row :gutter="16" class="wb-lower">
          <el-col :xs="24" :lg="15">
            <el-card shadow="never" class="wb-card">
              <template #header>
                <div class="wb-card-head">
                  <div>
                    <div class="wb-card-title">问题分布</div>
                    <div class="wb-card-sub">按严重级别与规则分布，数据与扫描详情页一致。</div>
                  </div>
                  <el-button link type="primary" @click="go('/checkup/scan')">
                    全部问题
                  </el-button>
                </div>
              </template>
              <div class="wb-severity-row">
                <div
                  v-for="item in severityCards"
                  :key="item.key"
                  class="wb-severity"
                  :class="`is-${item.key}`"
                >
                  <div class="wb-severity-label">
                    <span class="wb-dot"></span>{{ item.label }}
                  </div>
                  <div class="wb-severity-value">{{ item.value }}</div>
                  <div class="wb-severity-bar">
                    <span :style="{ width: `${item.percent}%` }"></span>
                  </div>
                  <div class="wb-severity-foot">占全部问题 {{ item.percent }}%</div>
                </div>
              </div>

              <div class="wb-sub-title">规则分布</div>
              <div v-if="workbench.findings.by_rule.length" class="wb-rule-list">
                <div v-for="rule in workbench.findings.by_rule.slice(0, 6)" :key="rule.rule_id" class="wb-rule-row">
                  <div class="wb-rule-name">
                    <el-tag :type="severityType(rule.severity)" size="small" effect="plain">
                      {{ rule.rule_id }}
                    </el-tag>
                    <span>{{ rule.rule_name || rule.dimension }}</span>
                  </div>
                  <div class="wb-rule-bar">
                    <span :style="{ width: `${rulePercent(rule.count)}%` }"></span>
                  </div>
                  <div class="wb-rule-count">{{ rule.count }} 条</div>
                </div>
              </div>
              <el-empty v-else :image-size="56" description="扫描完成后显示规则分布" />
            </el-card>

            <el-card shadow="never" class="wb-card">
              <template #header>
                <div class="wb-card-head">
                  <div>
                    <div class="wb-card-title">最近问题</div>
                    <div class="wb-card-sub">按严重度和最近更新排序，点处理进入问题工作流。</div>
                  </div>
                  <span class="wb-count">{{ workbench.findings.total }} 条</span>
                </div>
              </template>
              <div v-if="workbench.findings.recent.length" class="wb-finding-list">
                <div
                  v-for="finding in workbench.findings.recent"
                  :key="finding.id"
                  class="wb-finding"
                >
                  <el-tag :type="severityType(finding.severity)" size="small">
                    {{ severityLabel(finding.severity) }}
                  </el-tag>
                  <div class="wb-finding-main">
                    <div class="wb-finding-title">
                      <strong>{{ finding.rule_id }}</strong>
                      <span>{{ finding.rule_name }}</span>
                    </div>
                    <div class="wb-finding-meta">
                      {{ finding.asset_name || finding.technical_name || '—' }} ·
                      影响 {{ finding.affected_count }} 条 ·
                      {{ finding.status_label }}
                    </div>
                  </div>
                  <span class="wb-finding-time">{{ formatDateTime(finding.last_seen) }}</span>
                  <el-button link type="primary" @click="openFinding(finding)">
                    处理
                  </el-button>
                </div>
              </div>
              <el-empty v-else :image-size="56" description="还没有扫描问题" />
            </el-card>
          </el-col>

          <el-col :xs="24" :lg="9">
            <el-card shadow="never" class="wb-card">
              <template #header>
                <div class="wb-card-head">
                  <div>
                    <div class="wb-card-title">AI 建议与待确认项</div>
                    <div class="wb-card-sub">复用 agent_workflow 的会话与两阶段确认。</div>
                  </div>
                  <el-tag
                    :type="workbench.agent.pending_confirmations ? 'warning' : 'success'"
                    size="small"
                  >
                    {{ workbench.agent.pending_confirmations || 0 }} 待确认
                  </el-tag>
                </div>
              </template>
              <div class="wb-ai-block">
                <div class="wb-ai-label">最近建议</div>
                <div class="wb-ai-value">
                  {{ workbench.agent.last_suggestion || '暂无 AI 建议，可从 AI 接入发起数据源勘察。' }}
                </div>
                <div class="wb-ai-meta">
                  最近会话 {{ formatDateTime(workbench.agent.last_session_at) }} ·
                  {{ workbench.agent.last_session_actor || '—' }}
                </div>
              </div>
              <div v-if="workbench.agent.last_confirmation" class="wb-ai-confirm">
                <div>
                  <div class="wb-ai-label">最近确认单</div>
                  <div class="wb-ai-value">
                    {{ workbench.agent.last_confirmation.summary.source_name || '数据源' }} ·
                    {{ workbench.agent.last_confirmation.summary.assets || 0 }} 个资产 ·
                    {{ workbench.agent.last_confirmation.summary.fields || 0 }} 个字段
                  </div>
                </div>
                <el-tag
                  :type="workbench.agent.last_confirmation.status === 'committed' ? 'success' : 'warning'"
                  size="small"
                >
                  {{ confirmationLabel(workbench.agent.last_confirmation.status) }}
                </el-tag>
              </div>
              <el-button
                class="wb-ai-button"
                plain
                type="primary"
                v-hasPermi="['checkup:agent:query']"
                @click="go('/checkup/agent')"
              >
                <Icon icon="ep:magic-stick" class="mr-5px" />
                {{ workbench.agent.pending_confirmations ? '处理待确认项' : '打开 AI 接入' }}
              </el-button>
            </el-card>

            <el-card shadow="never" class="wb-card wb-timeline-card">
              <template #header>
                <div class="wb-card-head">
                  <div>
                    <div class="wb-card-title">操作时间线</div>
                    <div class="wb-card-sub">项目、接入、扫描、报告和交付的本地审计事件。</div>
                  </div>
                </div>
              </template>
              <el-timeline v-if="workbench.events.length" class="wb-timeline">
                <el-timeline-item
                  v-for="event in workbench.events"
                  :key="event.id"
                  :timestamp="formatDateTime(event.created_at)"
                  placement="top"
                >
                  <div class="wb-timeline-title">{{ event.label }}</div>
                  <div class="wb-timeline-meta">{{ event.actor }}</div>
                  <div v-if="event.detail.changed" class="wb-timeline-detail">
                    修改：{{ event.detail.changed.join('、') }}
                  </div>
                  <div v-else-if="event.detail.status" class="wb-timeline-detail">
                    状态：{{ event.detail.status }}
                  </div>
                </el-timeline-item>
              </el-timeline>
              <el-empty v-else :image-size="56" description="还没有操作记录" />
            </el-card>
          </el-col>
        </el-row>
      </template>
    </div>

    <el-dialog v-model="projectDialogVisible" title="新建体检项目" width="760px">
      <el-form
        ref="projectFormRef"
        v-loading="projectSaving"
        :model="projectForm"
        :rules="projectRules"
        label-width="96px"
      >
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="医院名称" prop="hospital_name">
              <el-input v-model="projectForm.hospital_name" maxlength="80" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="医院级别" prop="hospital_level">
              <el-select v-model="projectForm.hospital_level" class="w-1/1">
                <el-option
                  v-for="level in meta.hospital_levels"
                  :key="level"
                  :label="level"
                  :value="level"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责人" prop="owner">
              <el-input v-model="projectForm.owner" maxlength="40" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数据模式" prop="data_mode">
              <el-select v-model="projectForm.data_mode" class="w-1/1">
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
                v-model="projectForm.start_date"
                type="date"
                value-format="YYYY-MM-DD"
                class="w-1/1"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="结束日期" prop="end_date">
              <el-date-picker
                v-model="projectForm.end_date"
                type="date"
                value-format="YYYY-MM-DD"
                class="w-1/1"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="核心表数量" prop="table_budget">
              <el-input-number
                v-model="projectForm.table_budget"
                :min="1"
                :max="500"
                class="w-1/1"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="规则目录">
              <el-input :model-value="meta.catalog_version" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="体检范围" prop="systems">
              <el-checkbox-group v-model="projectForm.systems" class="wb-systems">
                <el-checkbox
                  v-for="system in meta.systems"
                  :key="system.code"
                  :value="system.code"
                  border
                >
                  {{ system.code }} · {{ system.name }}
                </el-checkbox>
              </el-checkbox-group>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="projectForm.notes" type="textarea" :rows="2" maxlength="500" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="projectDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="projectSaving" @click="submitProject">
          创建项目
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="sourceDialogVisible" title="登记数据源" width="760px">
      <el-form
        ref="sourceFormRef"
        v-loading="sourceSaving"
        :model="sourceForm"
        :rules="sourceRules"
        label-width="112px"
      >
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="数据源名称" prop="name">
              <el-input v-model="sourceForm.name" placeholder="例如 HIS 脱敏导出" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属系统">
              <el-select v-model="sourceForm.system" clearable class="w-1/1">
                <el-option
                  v-for="system in meta.systems"
                  :key="system.code"
                  :label="`${system.code} · ${system.name}`"
                  :value="system.code"
                />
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
          <el-col v-if="sourceForm.source_type === 'database'" :span="12">
            <el-form-item label="数据库类型" prop="db_type">
              <el-select v-model="sourceForm.db_type" class="w-1/1">
                <el-option label="SQLite" value="sqlite" />
                <el-option label="MySQL" value="mysql" />
                <el-option label="PostgreSQL" value="postgresql" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col
            v-if="sourceForm.source_type !== 'database' || sourceForm.db_type === 'sqlite'"
            :span="24"
          >
            <el-form-item
              :label="sourceForm.source_type === 'database' ? 'SQLite 文件' : '路径'"
              prop="path"
            >
              <el-input v-model="sourceForm.path" placeholder="C:\\hospital-export\\csv" />
            </el-form-item>
          </el-col>
          <template
            v-if="sourceForm.source_type === 'database' && sourceForm.db_type !== 'sqlite'"
          >
            <el-col :span="12">
              <el-form-item label="数据库主机" prop="db_host">
                <el-input v-model="sourceForm.db_host" />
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
                <el-input v-model="sourceForm.credential_env" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="连接密码">
                <el-input
                  v-model="sourceForm.credential_secret"
                  type="password"
                  show-password
                />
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
                <el-input v-model="sourceForm.credential_env" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="连接密码">
                <el-input
                  v-model="sourceForm.credential_secret"
                  type="password"
                  show-password
                />
              </el-form-item>
            </el-col>
          </template>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="sourceDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="sourceSaving" @click="submitSource">
          登记并预览
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="projectEditVisible" title="编辑体检项目" width="520px">
      <el-form v-loading="projectEditSaving" :model="projectEditForm" label-width="88px">
        <el-form-item label="负责人">
          <el-input v-model="projectEditForm.owner" maxlength="40" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="projectEditForm.end_date"
            type="date"
            value-format="YYYY-MM-DD"
            class="w-1/1"
          />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="projectEditForm.notes" type="textarea" :rows="3" maxlength="500" />
        </el-form-item>
        <el-alert
          type="info"
          :closable="false"
          title="项目启动后范围已冻结，只能修改负责人、结束日期和备注。"
        />
      </el-form>
      <template #footer>
        <el-button @click="projectEditVisible = false">取消</el-button>
        <el-button type="primary" :loading="projectEditSaving" @click="submitProjectEdit">
          保存
        </el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="previewVisible" title="确认数据资产" size="76%">
      <div v-loading="previewLoading" class="wb-preview">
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
          <div class="wb-preview-toolbar">
            <div>
              <strong>{{ preview.items.length }}</strong> 个文件 / 工作表 ·
              预览令牌有效至 {{ formatDateTime(preview.expires_at) }}
            </div>
            <el-button
              type="primary"
              v-hasPermi="['checkup:source:manage']"
              @click="confirmPreview"
            >
              确认并生成资产
            </el-button>
          </div>
          <el-table :data="preview.items" row-key="relative_path" size="small">
            <el-table-column label="文件 / 工作表" min-width="220">
              <template #default="scope">
                <div class="wb-preview-name">{{ scope.row.display_name }}</div>
                <div class="wb-muted">{{ scope.row.relative_path }}</div>
              </template>
            </el-table-column>
            <el-table-column label="建议资产" min-width="180">
              <template #default="scope">
                {{ scope.row.asset_suggestion.business_name || scope.row.technical_name }}
                <div class="wb-muted">{{ scope.row.asset_suggestion.domain }}</div>
              </template>
            </el-table-column>
            <el-table-column label="规模" width="130">
              <template #default="scope">
                {{ scope.row.row_count }} 行 / {{ scope.row.field_count }} 字段
              </template>
            </el-table-column>
            <el-table-column label="编码" prop="encoding" width="100" />
            <el-table-column label="敏感字段" width="130">
              <template #default="scope">
                {{ scope.row.fields.filter((item) => item.sensitivity_level !== 'low').length }} 个
              </template>
            </el-table-column>
          </el-table>
        </template>
      </div>
    </el-drawer>

    <el-dialog v-model="deliveryDialogVisible" title="客户交付确认" width="560px">
      <div v-loading="deliveryLoading">
        <el-alert
          v-if="workbench?.delivery.item"
          type="info"
          :closable="false"
          :title="`交付编号 ${workbench.delivery.item.id}`"
          class="mb-12px"
        />
        <el-form label-width="88px">
          <el-form-item label="客户姓名" required>
            <el-input v-model="deliveryForm.customer_name" maxlength="40" />
          </el-form-item>
          <el-form-item label="客户职务">
            <el-input v-model="deliveryForm.customer_title" maxlength="60" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="deliveryForm.note" type="textarea" :rows="3" maxlength="500" />
          </el-form-item>
        </el-form>
        <div v-if="workbench?.delivery.item" class="wb-delivery-link">
          <div class="wb-muted">客户只读页</div>
          <el-input :model-value="workbench.delivery.item.read_only_url" readonly>
            <template #append>
              <el-button @click="copyDeliveryLink">复制</el-button>
            </template>
          </el-input>
        </div>
      </div>
      <template #footer>
        <el-button @click="deliveryDialogVisible = false">取消</el-button>
        <el-button
          v-if="workbench?.delivery.status !== 'confirmed'"
          type="primary"
          :loading="deliverySubmitting"
          v-hasPermi="['checkup:report:delivery']"
          @click="submitDeliveryConfirm"
        >
          确认交付
        </el-button>
        <el-button
          v-else
          type="primary"
          plain
          v-hasPermi="['checkup:report:delivery']"
          @click="openReadOnly"
        >
          打开只读页
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script lang="ts" setup>
import * as CheckupApi from '@/api/checkup/project'
import * as SourceApi from '@/api/checkup/source'
import * as ScanApi from '@/api/checkup/scan'
import * as ReportApi from '@/api/checkup/report'
import * as WorkbenchApi from '@/api/checkup/workbench'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'

defineOptions({ name: 'CheckupWorkbench' })

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const projectLoading = ref(false)
const projects = ref<CheckupApi.CheckupProject[]>([])
const projectId = ref('')
const workbench = ref<WorkbenchApi.CheckupWorkbench>()
const meta = ref<CheckupApi.CheckupMeta>({
  catalog_version: 'v0.1',
  hospital_levels: [],
  data_modes: [],
  systems: [],
  scope_limits: { max_systems: 5, min_tables: 50, max_tables: 100, max_days: 14 }
})

const actionLoading = reactive({
  project: false,
  source: false,
  scan: false,
  report: false,
  download: false,
  delivery: false
})

const statusLabel = (value: string) =>
  ({ draft: '待启动', active: '进行中', archived: '已归档' })[value] || value
const statusType = (value: string): any =>
  ({ draft: 'warning', active: 'success', archived: 'info' })[value] || 'info'
const severityLabel = (value: string) =>
  ({ high: '高', medium: '中', low: '低' })[value] || value
const severityType = (value: string): any =>
  ({ high: 'danger', medium: 'warning', low: 'info' })[value] || 'info'
const formatDateTime = (value?: string) =>
  value ? value.replace('T', ' ').slice(0, 16) : '—'
const confirmationLabel = (value: string) =>
  ({ pending: '待确认', committed: '已确认', expired: '已过期', failed: '失败' })[value] || value

const loadProjects = async () => {
  projectLoading.value = true
  try {
    const data = await CheckupApi.getCheckupProjectPage({ limit: 100, offset: 0 })
    projects.value = data.items
    const queryProject = String(route.query.projectId || '')
    if (queryProject && data.items.some((item) => item.id === queryProject)) {
      projectId.value = queryProject
    } else if (
      !projectId.value ||
      !data.items.some((item) => item.id === projectId.value)
    ) {
      projectId.value = data.items[0]?.id || ''
    }
  } finally {
    projectLoading.value = false
  }
}

const loadWorkbench = async (silent = false) => {
  if (!projectId.value) {
    workbench.value = undefined
    return
  }
  if (!silent) loading.value = true
  try {
    workbench.value = await WorkbenchApi.getCheckupWorkbench(projectId.value)
  } catch (error: any) {
    ElMessage.error(error?.message || '工作台数据加载失败')
    workbench.value = undefined
  } finally {
    if (!silent) loading.value = false
  }
}

const refresh = async () => {
  await loadWorkbench(true)
  await loadProjects()
}

const handleProjectChange = async () => {
  router.replace({ query: { ...route.query, projectId: projectId.value } })
  await loadWorkbench()
}

const go = (path: string) => {
  router.push({ path, query: projectId.value ? { projectId: projectId.value } : {} })
}

const openFinding = (finding: ScanApi.CheckupFinding) => {
  router.push({
    path: '/checkup/scan',
    query: { projectId: projectId.value, findingId: finding.id }
  })
}

const rulePercent = (count: number) => {
  const max = Math.max(...(workbench.value?.findings.by_rule || []).map((item) => item.count), 1)
  return Math.max(4, Math.round((count / max) * 100))
}

const severityCards = computed(() => {
  const severity = workbench.value?.findings.severity || { high: 0, medium: 0, low: 0 }
  const total = Math.max(severity.high + severity.medium + severity.low, 1)
  return [
    { key: 'high', label: '高影响', value: severity.high, percent: Math.round((severity.high / total) * 100) },
    { key: 'medium', label: '中影响', value: severity.medium, percent: Math.round((severity.medium / total) * 100) },
    { key: 'low', label: '低影响', value: severity.low, percent: Math.round((severity.low / total) * 100) }
  ]
})

const sourceForConfirm = computed(() =>
  workbench.value?.sources.items.find((item) => item.asset_count === 0)
)

const steps = computed(() => {
  const data = workbench.value
  if (!data) return []
  const project = data.project
  const latestScan = data.scan.latest
  const latestReport = data.report.latest
  const delivery = data.delivery.item
  const reportReady = latestReport?.status === 'completed'
  const scanReady = ['completed', 'partial'].includes(latestScan?.status || '')

  const projectStep = {
    key: 'project',
    title: '登记项目',
    state: project.status === 'draft' ? 'progress' : 'done',
    stateLabel: project.status === 'draft' ? '进行中' : '已完成',
    badgeType: project.status === 'draft' ? 'warning' : 'success',
    metrics: [
      { label: '项目状态', value: statusLabel(project.status) },
      { label: '范围', value: `${project.scope.systems.length} 个系统` },
      { label: '表预算', value: `${project.scope.table_budget} 张` }
    ],
    action:
      project.status === 'draft'
        ? '启动项目'
        : project.status === 'active'
          ? '编辑项目'
          : '查看项目',
    disabled: false,
    loading: actionLoading.project,
    permission:
      project.status === 'draft'
        ? 'checkup:project:manage'
        : project.status === 'active'
          ? 'checkup:project:update'
          : 'checkup:project:query',
    run:
      project.status === 'draft'
        ? activateProject
        : project.status === 'active'
          ? openProjectEdit
          : () => go('/checkup/project'),
    extras: [],
    detailPath: '/checkup/project'
  }

  const hasSources = data.sources.total > 0
  const hasAssets = data.assets.total > 0
  const failedSource = data.sources.failed > 0 && !hasAssets
  const sourceState = hasAssets ? 'done' : failedSource ? 'error' : hasSources ? 'progress' : 'todo'
  const sourceStep = {
    key: 'source',
    title: '数据接入',
    state: sourceState,
    stateLabel: sourceState === 'done' ? '已完成' : sourceState === 'error' ? '异常' : sourceState === 'progress' ? '进行中' : '未开始',
    badgeType: sourceState === 'done' ? 'success' : sourceState === 'error' ? 'danger' : sourceState === 'progress' ? 'warning' : 'info',
    metrics: [
      { label: '数据源', value: `${data.sources.total} 个` },
      { label: '资产', value: `${data.assets.total} 个` },
      { label: '字段', value: `${data.assets.fields} 个` }
    ],
    action: hasAssets ? '新增数据源' : hasSources ? '确认资产' : '登记数据源',
    disabled: false,
    loading: actionLoading.source,
    permission: hasAssets ? 'checkup:source:create' : hasSources ? 'checkup:source:manage' : 'checkup:source:create',
    run: hasAssets ? openSourceForm : hasSources ? prepareAssetConfirm : openSourceForm,
    extras: hasAssets && sourceForConfirm.value
      ? [{
          label: '确认待接入资产',
          loading: actionLoading.source,
          disabled: false,
          permission: 'checkup:source:manage',
          run: prepareAssetConfirm
        }]
      : [],
    detailPath: '/checkup/source'
  }

  const scanState = !latestScan
    ? 'todo'
    : ['queued', 'running'].includes(latestScan.status)
      ? 'progress'
      : ['failed', 'partial'].includes(latestScan.status)
        ? 'error'
        : 'done'
  const scanStep = {
    key: 'scan',
    title: '规则扫描',
    state: scanState,
    stateLabel: scanState === 'done' ? '已完成' : scanState === 'error' ? '异常' : scanState === 'progress' ? '进行中' : '未开始',
    badgeType: scanState === 'done' ? 'success' : scanState === 'error' ? 'danger' : scanState === 'progress' ? 'warning' : 'info',
    metrics: [
      { label: '问题', value: `${data.findings.total} 条` },
      { label: '高影响', value: `${data.findings.severity.high} 条` },
      { label: '规则', value: latestScan ? `${latestScan.stats.rules || 0} 条` : '—' }
    ],
    action: !latestScan
      ? '执行扫描'
      : ['queued', 'running'].includes(latestScan.status)
        ? '扫描中'
        : ['failed', 'partial'].includes(latestScan.status)
          ? '重试扫描'
          : '重新扫描',
    disabled: project.status !== 'active' || ['queued', 'running'].includes(latestScan?.status || ''),
    loading: actionLoading.scan,
    permission: 'checkup:scan:run',
    run: runScan,
    extras: [],
    detailPath: '/checkup/scan'
  }

  const reportState = !latestReport
    ? 'todo'
    : latestReport.status === 'generating'
      ? 'progress'
      : latestReport.status === 'failed'
        ? 'error'
        : 'done'
  const reportStep = {
    key: 'report',
    title: '执行报告',
    state: reportState,
    stateLabel: reportState === 'done' ? '已完成' : reportState === 'error' ? '异常' : reportState === 'progress' ? '进行中' : '未开始',
    badgeType: reportState === 'done' ? 'success' : reportState === 'error' ? 'danger' : reportState === 'progress' ? 'warning' : 'info',
    metrics: [
      { label: '质量得分', value: latestReport?.summary?.score ?? '—' },
      { label: '问题', value: latestReport?.summary?.findings ?? '—' },
      { label: '报告', value: latestReport ? (latestReport.status === 'completed' ? '已生成' : '生成中') : '未生成' }
    ],
    action: !reportReady
      ? latestReport?.status === 'failed'
        ? '重新生成'
        : latestReport?.status === 'generating'
          ? '生成中'
          : '生成报告'
      : '重新生成',
    disabled: !scanReady || latestReport?.status === 'generating',
    loading: actionLoading.report,
    permission: 'checkup:report:generate',
    run: generateReport,
    extras: reportReady
      ? [{
          label: '下载 PDF',
          loading: actionLoading.download,
          disabled: false,
          permission: 'checkup:report:download',
          run: downloadReport
        }]
      : [],
    detailPath: '/checkup/report'
  }

  const deliveryState =
    data.delivery.status === 'confirmed'
      ? 'done'
      : data.delivery.status === 'pending'
        ? 'progress'
        : reportReady
          ? 'todo'
          : 'todo'
  const deliveryStep = {
    key: 'delivery',
    title: '客户交付',
    state: deliveryState,
    stateLabel: deliveryState === 'done' ? '已完成' : deliveryState === 'progress' ? '进行中' : '未开始',
    badgeType: deliveryState === 'done' ? 'success' : deliveryState === 'progress' ? 'warning' : 'info',
    metrics: [
      { label: '交付状态', value: deliveryStatusLabel(data.delivery.status) },
      { label: '确认人', value: delivery?.customer_name || '—' },
      { label: '确认时间', value: delivery?.confirmed_at ? formatDateTime(delivery.confirmed_at) : '—' }
    ],
    action:
      data.delivery.status === 'confirmed'
        ? '查看交付'
        : data.delivery.status === 'pending'
          ? '确认交付'
          : '创建交付链接',
    disabled: !reportReady,
    loading: actionLoading.delivery,
    permission: 'checkup:report:delivery',
    run:
      data.delivery.status === 'confirmed'
        ? openDeliveryDialog
        : data.delivery.status === 'pending'
          ? openDeliveryDialog
          : createDelivery,
    extras: data.delivery.status === 'confirmed'
      ? [{
          label: '打开只读页',
          loading: false,
          disabled: false,
          permission: 'checkup:report:delivery',
          run: openReadOnly
        }]
      : [],
    detailPath: '/checkup/report'
  }

  return [projectStep, sourceStep, scanStep, reportStep, deliveryStep]
})

const deliveryStatusLabel = (status: string) =>
  ({ none: '未创建', pending: '待客户确认', confirmed: '客户已确认' })[status] || status

const openProjectForm = () => {
  projectForm.value = {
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
  projectDialogVisible.value = true
}

const submitProject = async () => {
  try {
    await projectFormRef.value?.validate()
  } catch {
    return
  }
  projectSaving.value = true
  try {
    const created = await CheckupApi.createCheckupProject(projectForm.value)
    ElMessage.success('项目已创建，可继续启动项目')
    projectDialogVisible.value = false
    projectId.value = created.id
    router.replace({ query: { ...route.query, projectId: created.id } })
    await refresh()
  } finally {
    projectSaving.value = false
  }
}

const activateProject = async () => {
  if (!workbench.value) return
  try {
    await ElMessageBox.confirm(
      workbench.value.project.warnings.length
        ? `当前范围有 ${workbench.value.project.warnings.length} 条提示，确认按现有范围启动？`
        : '启动后范围会冻结，只能修改负责人、结束日期和备注。确认启动？',
      '启动体检项目',
      { type: 'warning' }
    )
    actionLoading.project = true
    await CheckupApi.activateCheckupProject({
      id: workbench.value.project.id,
      acknowledge_warnings: workbench.value.project.warnings.length > 0
    })
    ElMessage.success('项目已启动')
    await refresh()
  } catch {
    // 用户取消
  } finally {
    actionLoading.project = false
  }
}

const openProjectEdit = () => {
  if (!workbench.value) return
  projectEditForm.owner = workbench.value.project.owner
  projectEditForm.end_date = workbench.value.project.end_date
  projectEditForm.notes = workbench.value.project.notes
  projectEditVisible.value = true
}

const submitProjectEdit = async () => {
  if (!workbench.value) return
  if (!projectEditForm.owner.trim()) {
    ElMessage.error('负责人不能为空')
    return
  }
  projectEditSaving.value = true
  try {
    await CheckupApi.updateCheckupProject({
      id: workbench.value.project.id,
      owner: projectEditForm.owner,
      end_date: projectEditForm.end_date,
      notes: projectEditForm.notes
    })
    ElMessage.success('项目信息已更新')
    projectEditVisible.value = false
    await refresh()
  } finally {
    projectEditSaving.value = false
  }
}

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

const openSourceForm = () => {
  sourceForm.value = emptySourceForm()
  sourceForm.value.owner = workbench.value?.project.owner || ''
  sourceDialogVisible.value = true
}

const submitSource = async () => {
  try {
    await sourceFormRef.value?.validate()
  } catch {
    return
  }
  sourceSaving.value = true
  try {
    const payload = {
      ...sourceForm.value,
      project_id: projectId.value
    }
    if (payload.source_type !== 'database') {
      payload.db_type = null
    }
    const source = await SourceApi.createCheckupSource(payload)
    sourceDialogVisible.value = false
    ElMessage.success('数据源已登记，正在生成脱敏预览')
    await refresh()
    await previewSource(source.id)
  } finally {
    sourceSaving.value = false
  }
}

const previewSource = async (sourceId: string) => {
  previewVisible.value = true
  previewLoading.value = true
  preview.value = undefined
  try {
    preview.value = await SourceApi.previewCheckupSource({
      project_id: projectId.value,
      source_id: sourceId,
      limit: 20
    })
    await loadWorkbench(true)
  } finally {
    previewLoading.value = false
  }
}

const prepareAssetConfirm = async () => {
  const source = sourceForConfirm.value
  if (!source) {
    ElMessage.info('当前没有待确认的数据源')
    return
  }
  actionLoading.source = true
  try {
    await previewSource(source.id)
  } finally {
    actionLoading.source = false
  }
}

const confirmPreview = async () => {
  if (!preview.value) return
  try {
    await ElMessageBox.confirm(
      `将生成 ${preview.value.items.length} 个资产。确认后字段和敏感级别会写入项目，预览令牌失效。`,
      '确认生成资产',
      { type: 'warning' }
    )
    actionLoading.source = true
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
      project_id: projectId.value,
      source_id: preview.value.source_id,
      preview_token: preview.value.preview_token,
      assets
    })
    ElMessage.success('资产已确认')
    previewVisible.value = false
    await refresh()
  } catch {
    // 用户取消
  } finally {
    actionLoading.source = false
  }
}

const runScan = async () => {
  if (!workbench.value) return
  const latest = workbench.value.scan.latest
  actionLoading.scan = true
  try {
    if (latest && ['failed', 'partial'].includes(latest.status)) {
      await ScanApi.retryCheckupScan(projectId.value, latest.id)
    } else {
      await ScanApi.runCheckupScan({ project_id: projectId.value })
    }
    ElMessage.success('扫描已完成，工作台数字已刷新')
    await refresh()
  } finally {
    actionLoading.scan = false
  }
}

const generateReport = async () => {
  if (!workbench.value) return
  const latest = workbench.value.report.latest
  actionLoading.report = true
  try {
    if (latest?.status === 'failed') {
      await ReportApi.retryCheckupReport(projectId.value, latest.id)
    } else {
      await ReportApi.generateCheckupReport({ project_id: projectId.value })
    }
    ElMessage.success('执行报告已生成')
    await refresh()
  } finally {
    actionLoading.report = false
  }
}

const downloadReport = async () => {
  const report = workbench.value?.report.latest
  if (!report || report.status !== 'completed') return
  actionLoading.download = true
  try {
    const response: any = await ReportApi.downloadCheckupReportPdf(projectId.value, report.id)
    const blob = response.data || response
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${report.id}.pdf`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
    ElMessage.success('报告 PDF 已开始下载')
  } finally {
    actionLoading.download = false
  }
}

const createDelivery = async () => {
  const report = workbench.value?.report.latest
  if (!report || report.status !== 'completed') return
  actionLoading.delivery = true
  try {
    await ReportApi.createCheckupDelivery(projectId.value, report.id)
    ElMessage.success('客户只读交付链接已创建')
    await refresh()
  } finally {
    actionLoading.delivery = false
  }
}

const openDeliveryDialog = () => {
  deliveryForm.customer_name = workbench.value?.delivery.item?.customer_name || ''
  deliveryForm.customer_title = workbench.value?.delivery.item?.customer_title || ''
  deliveryForm.note = workbench.value?.delivery.item?.note || ''
  deliveryDialogVisible.value = true
}

const submitDeliveryConfirm = async () => {
  const delivery = workbench.value?.delivery.item
  if (!delivery) return
  if (deliveryForm.customer_name.trim().length < 2) {
    ElMessage.error('请填写至少 2 个字的客户姓名')
    return
  }
  deliverySubmitting.value = true
  try {
    await ReportApi.confirmCheckupDelivery({
      token: delivery.token,
      customer_name: deliveryForm.customer_name,
      customer_title: deliveryForm.customer_title,
      note: deliveryForm.note
    })
    ElMessage.success('客户交付已确认')
    deliveryDialogVisible.value = false
    await refresh()
  } finally {
    deliverySubmitting.value = false
  }
}

const copyDeliveryLink = async () => {
  const url = workbench.value?.delivery.item?.read_only_url
  if (!url) return
  await navigator.clipboard.writeText(url)
  ElMessage.success('链接已复制')
}

const openReadOnly = () => {
  const url = workbench.value?.delivery.item?.read_only_url
  if (url) window.open(url, '_blank')
}

const projectDialogVisible = ref(false)
const projectSaving = ref(false)
const projectFormRef = ref()
const projectForm = ref<any>({})
const projectEditVisible = ref(false)
const projectEditSaving = ref(false)
const projectEditForm = reactive({
  owner: '',
  end_date: '',
  notes: ''
})
const projectRules = {
  hospital_name: [{ required: true, message: '请填写医院名称', trigger: 'blur' }],
  hospital_level: [{ required: true, message: '请选择医院级别', trigger: 'change' }],
  owner: [{ required: true, message: '请填写负责人', trigger: 'blur' }],
  start_date: [{ required: true, message: '请选择开始日期', trigger: 'change' }],
  end_date: [{ required: true, message: '请选择结束日期', trigger: 'change' }],
  data_mode: [{ required: true, message: '请选择数据模式', trigger: 'change' }],
  systems: [{ required: true, message: '至少选择一个系统', trigger: 'change' }],
  table_budget: [{ required: true, message: '请填写核心表数量', trigger: 'change' }]
}
const sourceDialogVisible = ref(false)
const sourceSaving = ref(false)
const sourceFormRef = ref()
const previewVisible = ref(false)
const previewLoading = ref(false)
const preview = ref<SourceApi.CheckupPreviewResponse>()
const deliveryDialogVisible = ref(false)
const deliveryLoading = ref(false)
const deliverySubmitting = ref(false)
const deliveryForm = reactive({
  customer_name: '',
  customer_title: '',
  note: ''
})

onMounted(async () => {
  const [metaData] = await Promise.all([CheckupApi.getCheckupMeta(), loadProjects()])
  meta.value = metaData
  if (projectId.value) {
    await loadWorkbench()
  }
})
</script>

<style scoped>
.wb-page {
  padding-bottom: 28px;
}

.wb-top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 6px 2px 18px;
}

.wb-kicker {
  color: var(--el-color-primary);
  font-family: monospace;
  font-size: 10px;
  letter-spacing: 0.16em;
}

.wb-brand h1 {
  margin: 6px 0 4px;
  color: var(--el-text-color-primary);
  font-size: 26px;
  letter-spacing: -0.02em;
}

.wb-brand p {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.wb-top-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.wb-project-select {
  width: 360px;
}

.wb-option {
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}

.wb-option small {
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-empty {
  margin-top: 60px;
}

.wb-body {
  min-height: 360px;
}

.wb-project-band {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  padding: 22px 26px;
  border: 1px solid #dbeafe;
  border-radius: 14px;
  background: linear-gradient(120deg, #f0fdfa 0%, #ffffff 54%, #eff6ff 100%);
}

.wb-project-main {
  min-width: 230px;
}

.wb-project-label {
  color: #0f766e;
  font-family: monospace;
  font-size: 10px;
  letter-spacing: 0.12em;
}

.wb-project-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 7px;
  color: #0f172a;
  font-size: 20px;
  font-weight: 600;
}

.wb-project-code {
  margin-top: 5px;
  color: #64748b;
  font-family: monospace;
  font-size: 11px;
}

.wb-meta-grid {
  display: grid;
  flex: 1;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px 22px;
}

.wb-meta-item {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;
  padding-left: 12px;
  border-left: 2px solid #ccfbf1;
}

.wb-meta-item span {
  color: #64748b;
  font-size: 11px;
}

.wb-meta-item strong {
  overflow: hidden;
  color: #0f172a;
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wb-meta-item small {
  color: #64748b;
  font-size: 11px;
  font-weight: 400;
}

.wb-steps {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}

.wb-step {
  position: relative;
  display: flex;
  min-height: 190px;
  flex-direction: column;
  padding: 14px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  background: var(--el-bg-color);
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease;
}

.wb-step:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 8px 22px rgb(15 23 42 / 6%);
}

.wb-step.is-progress {
  border-color: #f59e0b;
  background: linear-gradient(180deg, #fffbeb 0%, #ffffff 46%);
}

.wb-step.is-done {
  border-color: #99f6e4;
  background: linear-gradient(180deg, #f0fdfa 0%, #ffffff 48%);
}

.wb-step.is-error {
  border-color: #fca5a5;
  background: linear-gradient(180deg, #fef2f2 0%, #ffffff 48%);
}

.wb-step-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.wb-step-index {
  display: grid;
  width: 24px;
  height: 24px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
  font-size: 11px;
  font-weight: 700;
}

.wb-step.is-done .wb-step-index {
  background: #ccfbf1;
  color: #0f766e;
}

.wb-step.is-progress .wb-step-index {
  background: #fef3c7;
  color: #b45309;
}

.wb-step.is-error .wb-step-index {
  background: #fee2e2;
  color: #b91c1c;
}

.wb-step-name {
  flex: 1;
  color: var(--el-text-color-primary);
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.wb-step-metrics {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin: 16px 0 12px;
}

.wb-step-metric {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.wb-step-metric span {
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-step-metric strong {
  overflow: hidden;
  color: var(--el-text-color-primary);
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wb-step-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  margin-top: auto;
}

.wb-lower {
  margin-top: 16px;
}

.wb-card {
  margin-bottom: 16px;
  border-color: var(--el-border-color-lighter);
  border-radius: 12px;
}

.wb-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.wb-card-title {
  color: var(--el-text-color-primary);
  font-size: 15px;
  font-weight: 600;
}

.wb-card-sub {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-count {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.wb-severity-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.wb-severity {
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  background: var(--el-fill-color-lighter);
}

.wb-severity-label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--el-color-info);
}

.wb-severity.is-high .wb-dot {
  background: var(--el-color-danger);
}

.wb-severity.is-medium .wb-dot {
  background: var(--el-color-warning);
}

.wb-severity.is-low .wb-dot {
  background: var(--el-color-info);
}

.wb-severity-value {
  margin-top: 6px;
  color: var(--el-text-color-primary);
  font-size: 24px;
  font-weight: 700;
}

.wb-severity-bar,
.wb-rule-bar {
  overflow: hidden;
  height: 5px;
  margin-top: 8px;
  border-radius: 99px;
  background: var(--el-border-color-lighter);
}

.wb-severity-bar span,
.wb-rule-bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--el-color-info);
}

.wb-severity.is-high .wb-severity-bar span {
  background: var(--el-color-danger);
}

.wb-severity.is-medium .wb-severity-bar span {
  background: var(--el-color-warning);
}

.wb-severity-foot {
  margin-top: 5px;
  color: var(--el-text-color-secondary);
  font-size: 10px;
}

.wb-sub-title {
  margin: 18px 0 10px;
  color: var(--el-text-color-primary);
  font-size: 12px;
  font-weight: 600;
}

.wb-rule-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.wb-rule-row {
  display: grid;
  grid-template-columns: minmax(190px, 1.2fr) minmax(80px, 1fr) 52px;
  align-items: center;
  gap: 10px;
}

.wb-rule-name {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  color: var(--el-text-color-regular);
  font-size: 12px;
}

.wb-rule-name span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wb-rule-bar span {
  background: var(--el-color-primary-light-3);
}

.wb-rule-count {
  color: var(--el-text-color-secondary);
  font-size: 11px;
  text-align: right;
}

.wb-finding-list {
  display: flex;
  flex-direction: column;
}

.wb-finding {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--el-border-color-lighter);
}

.wb-finding:last-child {
  border-bottom: 0;
}

.wb-finding-main {
  min-width: 0;
  flex: 1;
}

.wb-finding-title {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  color: var(--el-text-color-primary);
  font-size: 12px;
}

.wb-finding-title span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wb-finding-meta {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-finding-time {
  flex: none;
  color: var(--el-text-color-secondary);
  font-family: monospace;
  font-size: 10px;
}

.wb-ai-block {
  padding: 12px;
  border-radius: 10px;
  background: linear-gradient(120deg, #eff6ff 0%, #f8fafc 100%);
}

.wb-ai-label {
  color: var(--el-text-color-secondary);
  font-size: 10px;
  letter-spacing: 0.06em;
}

.wb-ai-value {
  margin-top: 6px;
  color: var(--el-text-color-primary);
  font-size: 13px;
  line-height: 1.55;
}

.wb-ai-meta {
  margin-top: 8px;
  color: var(--el-text-color-secondary);
  font-size: 10px;
}

.wb-ai-confirm {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-top: 10px;
  padding: 10px 12px;
  border: 1px dashed var(--el-border-color);
  border-radius: 9px;
}

.wb-ai-button {
  width: 100%;
  margin-top: 12px;
}

.wb-timeline-card :deep(.el-card__body) {
  max-height: 420px;
  overflow: auto;
}

.wb-timeline {
  padding-left: 2px;
}

.wb-timeline-title {
  color: var(--el-text-color-primary);
  font-size: 12px;
  font-weight: 600;
}

.wb-timeline-meta {
  margin-top: 2px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-timeline-detail {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 10px;
}

.wb-systems {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
  width: 100%;
}

.wb-systems :deep(.el-checkbox) {
  margin-right: 0;
}

.wb-preview-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.wb-preview-name {
  color: var(--el-text-color-primary);
  font-weight: 600;
}

.wb-muted {
  margin-top: 3px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.wb-delivery-link {
  margin-top: 10px;
}

@media (max-width: 1200px) {
  .wb-steps {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .wb-top,
  .wb-project-band {
    flex-direction: column;
    align-items: flex-start;
  }

  .wb-top-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .wb-project-select {
    width: 100%;
  }

  .wb-meta-grid {
    width: 100%;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .wb-steps,
  .wb-severity-row,
  .wb-systems {
    grid-template-columns: 1fr;
  }

  .wb-rule-row {
    grid-template-columns: 1fr 60px;
  }

  .wb-rule-bar {
    display: none;
  }
}
</style>
