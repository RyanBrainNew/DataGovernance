<template>
  <div class="checkup-home">
    <el-card shadow="never" class="hero-card">
      <div class="hero-copy">
        <div class="hero-kicker">DATA GOVERNANCE CHECKUP</div>
        <h1>医院数据治理体检</h1>
        <p>
          先治理，再智能。围绕项目范围、数据接入、规则扫描和报告交付，
          在一个工作区完成医院数据治理体检。
        </p>
        <div class="hero-actions">
          <el-button type="primary" size="large" @click="go('/checkup/project')">
            进入体检项目
          </el-button>
          <el-button size="large" @click="go('/checkup/agent')">打开 AI 接入</el-button>
        </div>
      </div>
      <div class="hero-meta">
        <el-tag effect="plain" type="success">v0.1</el-tag>
        <span>固定范围 · 固定周期 · 固定交付物</span>
        <small>单机部署 · 数据不出院</small>
      </div>
    </el-card>

    <div class="section-head">
      <div>
        <div class="section-kicker">WORKSPACE</div>
        <h2>体检工作区</h2>
      </div>
      <span>从项目启动到报告交付</span>
    </div>

    <el-row :gutter="12">
      <el-col
        v-for="entry in entries"
        :key="entry.path"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="8"
        :xl="8"
        class="mb-12px"
      >
        <el-card
          v-hasPermi="[entry.permission]"
          shadow="hover"
          class="entry-card"
          @click="go(entry.path)"
        >
          <div class="entry-icon" :style="{ color: entry.color, background: entry.background }">
            <Icon :icon="entry.icon" :size="24" />
          </div>
          <div class="entry-copy">
            <h3>{{ entry.name }}</h3>
            <p>{{ entry.description }}</p>
          </div>
          <Icon icon="ep:arrow-right" class="entry-arrow" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="note-card">
      <div class="note-title">当前版本边界</div>
      <p>
        v0.1 只覆盖体检交付主线：项目启动 → 数据接入 → 自动扫描 → 问题分析 → 报告交付。
        不包含自动编码、DRG 分组优化和医保控费建议。
      </p>
    </el-card>
  </div>
</template>

<script lang="ts" setup>
import { useRouter } from 'vue-router'

defineOptions({ name: 'Index' })

const router = useRouter()

const entries = [
  {
    name: '体检项目',
    description: '创建项目、锁定范围、跟踪交付状态',
    path: '/checkup/project',
    permission: 'checkup:project:query',
    icon: 'ep:files',
    color: '#0f766e',
    background: '#ccfbf1'
  },
  {
    name: '数据接入',
    description: '登记文件、目录、SFTP 或数据库数据源',
    path: '/checkup/source',
    permission: 'checkup:source:query',
    icon: 'ep:connection',
    color: '#1d4ed8',
    background: '#dbeafe'
  },
  {
    name: '扫描与问题',
    description: '运行规则包、查看问题并跟踪整改',
    path: '/checkup/scan',
    permission: 'checkup:scan:query',
    icon: 'ep:aim',
    color: '#b45309',
    background: '#fef3c7'
  },
  {
    name: '执行报告',
    description: '生成三页执行报告与完整附录',
    path: '/checkup/report',
    permission: 'checkup:report:query',
    icon: 'ep:document',
    color: '#7e22ce',
    background: '#f3e8ff'
  },
  {
    name: 'AI 接入',
    description: '对话发起接入，人工确认后执行',
    path: '/checkup/agent',
    permission: 'checkup:agent:query',
    icon: 'ep:magic-stick',
    color: '#0369a1',
    background: '#e0f2fe'
  }
]

const go = (path: string) => router.push(path)
</script>

<style scoped>
.checkup-home {
  padding-bottom: 24px;
}

.hero-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  padding: 34px 38px;
  background: linear-gradient(120deg, #f0fdfa 0%, #ffffff 58%, #eff6ff 100%);
  border: 1px solid #dbeafe;
  border-radius: 12px;
}

.hero-kicker,
.section-kicker {
  color: #0f766e;
  font-family: monospace;
  font-size: 10px;
  letter-spacing: 0.14em;
}

.hero-copy h1 {
  margin: 8px 0 10px;
  color: #0f172a;
  font-size: 30px;
  letter-spacing: -0.02em;
}

.hero-copy p {
  max-width: 680px;
  margin: 0;
  color: #475569;
  font-size: 14px;
  line-height: 1.8;
}

.hero-actions {
  display: flex;
  gap: 10px;
  margin-top: 22px;
}

.hero-meta {
  display: flex;
  min-width: 176px;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  padding-left: 28px;
  border-left: 1px solid #dbeafe;
  color: #475569;
  font-size: 13px;
}

.hero-meta small {
  color: #94a3b8;
  font-size: 12px;
}

.section-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin: 24px 2px 12px;
}

.section-head h2 {
  margin: 4px 0 0;
  color: #0f172a;
  font-size: 19px;
}

.section-head span {
  color: #94a3b8;
  font-size: 12px;
}

.entry-card :deep(.el-card__body) {
  display: flex;
  min-height: 92px;
  align-items: center;
  gap: 14px;
  padding: 18px;
  cursor: pointer;
  border-radius: 10px;
}

.entry-card {
  border-radius: 10px;
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease;
}

.entry-card:hover {
  transform: translateY(-2px);
}

.entry-icon {
  display: grid;
  width: 46px;
  height: 46px;
  flex: none;
  place-items: center;
  border-radius: 12px;
}

.entry-copy {
  min-width: 0;
  flex: 1;
}

.entry-copy h3 {
  margin: 0 0 5px;
  color: #0f172a;
  font-size: 15px;
}

.entry-copy p {
  margin: 0;
  color: #64748b;
  font-size: 12px;
  line-height: 1.55;
}

.entry-arrow {
  flex: none;
  color: #cbd5e1;
}

.note-card {
  margin-top: 4px;
  border-radius: 10px;
}

.note-title {
  margin-bottom: 6px;
  color: #334155;
  font-size: 13px;
  font-weight: 600;
}

.note-card p {
  margin: 0;
  color: #64748b;
  font-size: 12px;
  line-height: 1.7;
}

@media (max-width: 768px) {
  .hero-card :deep(.el-card__body) {
    flex-direction: column;
    align-items: flex-start;
    padding: 24px;
  }

  .hero-meta {
    width: 100%;
    padding-top: 18px;
    padding-left: 0;
    border-top: 1px solid #dbeafe;
    border-left: 0;
  }
}
</style>
