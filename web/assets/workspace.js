/* 澄源 · 医院数据治理体检 —— 项目工作区
 * 纯前端 JS，无构建步骤；所有数据来自本机 FastAPI /api。
 */

const ICONS = {
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.7-4L3 10"/><path d="M4 5v5h5"/><path d="M4 13a8 8 0 0 0 14.7 4L21 14"/><path d="M20 19v-5h-5"/>',
  arrow: '<path d="M4 12h15M14 7l5 5-5 5"/>',
  back: '<path d="M20 12H5M10 7l-5 5 5 5"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
  building: '<path d="M4 21V5l8-2v18"/><path d="M12 8h8v13"/><path d="M7 8h2M7 12h2M7 16h2M15 12h2M15 16h2"/>',
  database: '<ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/><path d="M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  check: '<path d="M4 12.5 9 17l11-11"/>',
  checkSmall: '<path d="m5 12 4 4L19 6"/>',
  alert: '<path d="M12 4 3 20h18L12 4Z"/><path d="M12 9v5M12 17h.01"/>',
  shield: '<path d="M12 3 5 6v5c0 4.2 2.9 7.6 7 9 4.1-1.4 7-4.8 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
  edit: '<path d="m4 20 4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z"/><path d="M14 6l3 3"/>',
  archive: '<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v12h14V8"/><path d="M10 12h4"/>',
  play: '<path d="m8 5 11 7-11 7V5Z"/>',
  spark: '<path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3Z"/><path d="m18 16 .7 2.3L21 19l-2.3.7L18 22l-.7-2.3L15 19l2.3-.7L18 16Z"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>',
};

const STATUS_META = {
  draft: { label: "待启动", badge: "amber" },
  active: { label: "进行中", badge: "green" },
  archived: { label: "已归档", badge: "quiet" },
};

const ACTION_LABELS = {
  "project.created": "创建项目",
  "project.updated": "修改项目",
  "project.activated": "启动项目",
  "project.archived": "归档项目",
};

const FIELD_LABELS = {
  hospital_name: "医院名称",
  hospital_level: "医院级别",
  owner: "负责人",
  start_date: "开始日期",
  end_date: "结束日期",
  data_mode: "数据模式",
  systems: "体检范围",
  table_budget: "核心表数量",
  notes: "备注",
};

const STEPS = [
  { key: "draft", label: "项目启动", desc: "锁定范围与数据请求" },
  { key: "active", label: "数据接入", desc: "连接器、元数据、授权" },
  { key: "scan", label: "自动扫描", desc: "32 条规则、问题证据" },
  { key: "analysis", label: "问题分析", desc: "定责、整改建议" },
  { key: "report", label: "报告交付", desc: "3 页报告 + 附录" },
];

const state = {
  route: { name: "list", id: null },
  meta: null,
  projects: [],
  total: 0,
  stats: { draft: 0, active: 0, archived: 0 },
  query: "",
  status: "",
  loading: true,
  error: null,
  detail: null,
  detailLoading: false,
  detailError: null,
  audit: [],
  modal: null,
  searchTimer: null,
  toastTimer: null,
  operator: localStorage.getItem("checkup.operator") || "交付负责人",
};

class ApiError extends Error {
  constructor(status, error) {
    super(error?.message || "请求失败");
    this.status = status;
    this.error = error || {};
  }
}

function icon(name, size = 16) {
  const glyph = ICONS[name] || ICONS.info;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${glyph}</svg>`;
}

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function fmtDay(value) {
  return String(value || "").slice(5).replace("-", "/");
}

function fmtDate(value) {
  return String(value || "").replaceAll("-", "/");
}

function fmtDateTime(value) {
  return String(value || "").replace("T", " ").slice(0, 16);
}

function daysBetween(start, end) {
  if (!start || !end) return 0;
  return Math.round((new Date(`${end}T00:00:00`) - new Date(`${start}T00:00:00`)) / 86400000) + 1;
}

function initials(name) {
  return String(name || "交").trim().slice(0, 1) || "交";
}

function statusBadge(status, withTestId = false) {
  const meta = STATUS_META[status] || { label: status, badge: "quiet" };
  const testId = withTestId ? ' data-testid="status-badge"' : "";
  return `<span class="badge badge-${meta.badge}"${testId}>${esc(meta.label)}</span>`;
}

async function api(path, options = {}) {
  const headers = {
    Accept: "application/json",
    "X-Operator": encodeURIComponent(state.operator),
    ...(options.headers || {}),
  };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(0, {
      code: "NETWORK_ERROR",
      message: "连接不上本机服务，请确认后端已启动",
    });
  }
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    throw new ApiError(response.status, {
      code: "BAD_RESPONSE",
      message: "服务返回了无法解析的内容",
    });
  }
  if (!response.ok) {
    throw new ApiError(response.status, data?.error || { message: `请求失败（${response.status}）` });
  }
  return data;
}

function showToast(message, tone = "ok") {
  const root = document.getElementById("toastRoot");
  root.innerHTML = `<div class="toast">${icon(tone === "error" ? "alert" : "check", 16)}<span>${esc(message)}</span></div>`;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    root.innerHTML = "";
  }, 3400);
}

function setOperator(name) {
  state.operator = String(name || "").trim().slice(0, 40) || "交付负责人";
  localStorage.setItem("checkup.operator", state.operator);
  document.getElementById("operatorAvatar").textContent = initials(state.operator);
  document.getElementById("operatorAvatar").title = `当前操作人：${state.operator}`;
}

function scopeWarningsPreview(values) {
  const warnings = [];
  if (values.systems.length > 5) {
    warnings.push(`已选择 ${values.systems.length} 个系统，超过标准范围 5 个。`);
  }
  if (values.table_budget < 50) {
    warnings.push(`核心表数量 ${values.table_budget} 张，低于标准范围 50–100 张。`);
  }
  if (values.table_budget > 100) {
    warnings.push(`核心表数量 ${values.table_budget} 张，超过标准范围 50–100 张。`);
  }
  const days = daysBetween(values.start_date, values.end_date);
  if (days > 14) {
    warnings.push(`项目周期 ${days} 天，超过标准 2 周。`);
  }
  return warnings;
}

function todayISO(offset = 0) {
  const now = new Date();
  now.setDate(now.getDate() + offset);
  return now.toISOString().slice(0, 10);
}

/* ---------------- 列表 ---------------- */

function tabButton(value, label, count) {
  const active = state.status === value;
  return `<button class="ws-tab ${active ? "is-active" : ""}" role="tab" aria-selected="${active}" data-action="filter-status" data-status="${value}">${esc(label)}<span class="count">${count}</span></button>`;
}

function statCards() {
  const total = state.stats.draft + state.stats.active + state.stats.archived;
  return `
    <div class="stat"><div class="stat-label">全部项目</div><div class="stat-value">${total}</div><div class="stat-foot">本机 SQLite 持久化</div></div>
    <div class="stat"><div class="stat-label">待启动</div><div class="stat-value">${state.stats.draft}</div><div class="stat-foot">范围待确认，尚未冻结</div></div>
    <div class="stat"><div class="stat-label">进行中</div><div class="stat-value">${state.stats.active}</div><div class="stat-foot">进入数据接入阶段</div></div>
    <div class="stat"><div class="stat-label">已归档</div><div class="stat-value">${state.stats.archived}</div><div class="stat-foot">报告已交付，只读保留</div></div>`;
}

function renderListPage() {
  document.getElementById("crumb").textContent = "项目工作区";
  document.getElementById("navProjects").classList.add("is-active");
  const total = state.stats.draft + state.stats.active + state.stats.archived;
  document.getElementById("view").innerHTML = `
    <div class="page-head ws-page-head">
      <div>
        <h1 class="page-title">体检项目</h1>
        <p class="ws-page-sub">一次体检 = 固定范围 + 2 周 + 3 页报告。先建项目、锁定范围，再进入数据接入。项目只保存在本机。</p>
      </div>
      <div class="ws-head-actions">
        <button class="btn btn-secondary" data-action="refresh">${icon("refresh", 14)}刷新</button>
        <button class="btn btn-primary" data-action="new-project" data-testid="new-project">${icon("plus", 14)}新建体检项目</button>
      </div>
    </div>

    <div class="stat-grid" id="listStats">${statCards()}</div>

    <div class="card" style="margin-top:14px">
      <div class="ws-toolbar">
        <div class="ws-tabs" role="tablist" aria-label="按项目状态筛选">
          ${tabButton("", "全部", total)}
          ${tabButton("draft", "待启动", state.stats.draft)}
          ${tabButton("active", "进行中", state.stats.active)}
          ${tabButton("archived", "已归档", state.stats.archived)}
        </div>
        <input class="input input-search" type="search" placeholder="搜索医院、项目编号、负责人" value="${esc(state.query)}" data-input="project-query" aria-label="搜索项目">
        <span class="ws-toolbar-meta" id="resultMeta">${state.loading ? "加载中…" : `共 ${state.total} 个项目`}</span>
      </div>
      <div class="table-wrap">
        <table class="ws-table">
          <thead>
            <tr>
              <th>项目</th>
              <th>医院级别</th>
              <th>负责人</th>
              <th>交付周期</th>
              <th>体检范围</th>
              <th>状态</th>
              <th>最后更新</th>
            </tr>
          </thead>
          <tbody id="projectRows"></tbody>
        </table>
      </div>
      <div id="listState"></div>
    </div>`;
  paintList();
}

function skeletonRows(count = 4) {
  return Array.from(
    { length: count },
    () => `<tr class="ws-skeleton-row">
      <td><div class="ws-skeleton is-wide"></div><div class="ws-skeleton is-short" style="margin-top:7px"></div></td>
      <td><div class="ws-skeleton is-short"></div></td>
      <td><div class="ws-skeleton is-short"></div></td>
      <td><div class="ws-skeleton"></div></td>
      <td><div class="ws-skeleton is-wide"></div></td>
      <td><div class="ws-skeleton is-short"></div></td>
      <td><div class="ws-skeleton is-short"></div></td>
    </tr>`
  ).join("");
}

function projectRows() {
  return state.projects
    .map((project) => {
      const systems = project.scope.systems;
      const chips = systems
        .slice(0, 3)
        .map((system) => `<span class="ws-mini-chip">${esc(system.code)}</span>`)
        .join("");
      const more = systems.length > 3 ? `<span class="ws-mini-chip is-more">+${systems.length - 3}</span>` : "";
      return `<tr class="ws-row" data-action="open-project" data-id="${esc(project.id)}" data-testid="project-row" tabindex="0">
        <td>
          <div class="ws-project-cell">
            <span class="ws-project-name">${esc(project.hospital_name)}</span>
            <span class="ws-project-id">${esc(project.id)}</span>
          </div>
        </td>
        <td class="ws-nowrap">${esc(project.hospital_level)}</td>
        <td class="ws-nowrap">${esc(project.owner)}</td>
        <td class="ws-nowrap">${fmtDay(project.start_date)} → ${fmtDay(project.end_date)}<div class="ws-subtle">${daysBetween(project.start_date, project.end_date)} 天</div></td>
        <td>
          <div class="ws-scope-cell">${chips}${more}</div>
          <div class="ws-subtle">预计 ${project.scope.table_budget} 张表</div>
        </td>
        <td>${statusBadge(project.status)}</td>
        <td class="ws-subtle ws-nowrap">${fmtDateTime(project.updated_at)}</td>
      </tr>`;
    })
    .join("");
}

function paintList() {
  if (state.route.name !== "list" || !document.getElementById("projectRows")) return;

  const total = state.stats.draft + state.stats.active + state.stats.archived;
  document.getElementById("listStats").innerHTML = statCards();
  document.querySelectorAll(".ws-tab").forEach((tab) => {
    const value = tab.dataset.status;
    const count = value === "" ? total : state.stats[value] || 0;
    const active = state.status === value;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-selected", String(active));
    const badge = tab.querySelector(".count");
    if (badge) badge.textContent = String(count);
  });

  const meta = document.getElementById("resultMeta");
  if (meta) meta.textContent = state.loading ? "加载中…" : `共 ${state.total} 个项目`;

  const rows = document.getElementById("projectRows");
  const listState = document.getElementById("listState");
  if (state.loading) {
    rows.innerHTML = skeletonRows();
    listState.innerHTML = "";
    return;
  }
  if (state.error) {
    rows.innerHTML = "";
    listState.innerHTML = `<div class="ws-error" data-testid="list-error">
      <div class="ws-error-icon">${icon("alert", 20)}</div>
      <h3>项目列表加载失败</h3>
      <p>${esc(state.error.message)}。数据没有丢失，可以重试。</p>
      <button class="btn btn-secondary" data-action="refresh">${icon("refresh", 14)}重试</button>
    </div>`;
    return;
  }
  if (!state.projects.length) {
    rows.innerHTML = "";
    const filtered = Boolean(state.query || state.status);
    listState.innerHTML = `<div class="ws-empty" data-testid="empty-state">
      <div class="ws-empty-icon">${icon(filtered ? "search" : "folder", 20)}</div>
      <h3>${filtered ? "没有匹配的项目" : "还没有体检项目"}</h3>
      <p>${filtered ? "试试清空搜索或切换状态筛选。" : "从一家医院开始：锁定 5 个核心系统、50–100 张表，2 周内交付第一份数据体检报告。"}</p>
      ${filtered ? `<button class="btn btn-secondary" data-action="clear-filters">清空筛选</button>` : `<button class="btn btn-primary" data-action="new-project">${icon("plus", 14)}新建第一个项目</button>`}
    </div>`;
    return;
  }
  rows.innerHTML = projectRows();
  listState.innerHTML = "";
}

async function loadProjects() {
  state.loading = true;
  state.error = null;
  paintList();
  const params = new URLSearchParams({ limit: "100" });
  if (state.query.trim()) params.set("q", state.query.trim());
  if (state.status) params.set("status", state.status);
  try {
    const data = await api(`/api/projects?${params}`);
    state.projects = data.items;
    state.total = data.total;
    state.stats = data.stats;
    state.loading = false;
    document.getElementById("projectCount").textContent = String(data.total);
  } catch (error) {
    state.loading = false;
    state.error = error;
  }
  paintList();
}

/* ---------------- 详情 ---------------- */

function renderDetailLoading() {
  document.getElementById("view").innerHTML = `
    <a class="ws-back" href="#/projects">${icon("back", 14)}返回项目列表</a>
    <div class="ws-skeleton is-wide" style="height:28px;max-width:420px"></div>
    <div class="ws-summary" style="margin-top:18px">
      ${Array.from({ length: 4 }, () => `<div class="ws-summary-card"><div class="ws-skeleton is-short"></div><div class="ws-skeleton is-wide" style="margin-top:10px"></div></div>`).join("")}
    </div>
    <div class="card" style="margin-top:14px;padding:18px"><div class="ws-skeleton is-wide"></div><div class="ws-skeleton" style="margin-top:10px"></div></div>`;
}

function renderDetailError(error) {
  document.getElementById("view").innerHTML = `
    <a class="ws-back" href="#/projects">${icon("back", 14)}返回项目列表</a>
    <div class="ws-error card" data-testid="detail-error">
      <div class="ws-error-icon">${icon("alert", 20)}</div>
      <h3>项目加载失败</h3>
      <p>${esc(error.message)}</p>
      <button class="btn btn-secondary" data-action="retry-detail">重试</button>
    </div>`;
}

function stepIndex(status) {
  if (status === "draft") return 0;
  if (status === "active") return 1;
  return 4;
}

function renderSteps(project) {
  const current = stepIndex(project.status);
  return STEPS.map((step, index) => {
    const done = index < current;
    const now = index === current && project.status !== "archived";
    return `<div class="step ${done ? "is-done" : ""} ${now ? "is-now" : ""}">
      <span class="ws-step-dot">${done ? icon("checkSmall", 9) : index + 1}</span>
      <span><strong>${esc(step.label)}</strong><br><span class="ws-subtle">${esc(step.desc)}</span></span>
    </div>`;
  }).join("");
}

function auditText(event) {
  const detail = event.detail || {};
  if (event.action === "project.created") {
    return `范围 ${detail.systems?.length || 0} 个系统 / ${detail.table_budget || 0} 张表`;
  }
  if (event.action === "project.updated") {
    const names = (detail.changed || []).map((key) => FIELD_LABELS[key] || key);
    return names.length ? `修改：${names.join("、")}` : "提交了修改";
  }
  if (event.action === "project.activated") {
    const count = detail.acknowledged_warnings?.length || 0;
    return count ? `启动项目，确认 ${count} 条范围提示` : "启动项目，范围已冻结";
  }
  if (event.action === "project.archived") {
    return "项目归档，结果转为只读";
  }
  return "";
}

function renderDetailPage() {
  const project = state.detail;
  if (state.detailLoading) {
    renderDetailLoading();
    return;
  }
  if (state.detailError) {
    renderDetailError(state.detailError);
    return;
  }
  if (!project) {
    renderDetailLoading();
    return;
  }

  document.getElementById("crumb").textContent = project.hospital_name;
  const warnings = project.warnings || [];
  const systems = project.scope.systems;
  const days = daysBetween(project.start_date, project.end_date);
  const canEdit = project.status === "draft";

  document.getElementById("view").innerHTML = `
    <a class="ws-back" href="#/projects">${icon("back", 14)}返回项目列表</a>

    <div class="page-head ws-page-head">
      <div>
        <div class="ws-detail-title-row">
          <h1 class="page-title ws-detail-title" data-testid="detail-title">${esc(project.hospital_name)}</h1>
          ${statusBadge(project.status, true)}
        </div>
        <div class="ws-detail-meta">
          <span>项目编号 <code>${esc(project.id)}</code></span>
          <span>${esc(project.hospital_level)}</span>
          <span>负责人 ${esc(project.owner)}</span>
          <span>范围快照 ${esc(project.scope.catalog_version)}</span>
        </div>
      </div>
      <div class="ws-head-actions">
        ${canEdit ? `<button class="btn btn-secondary" data-action="edit-project">${icon("edit", 14)}编辑范围</button>` : ""}
        ${project.status !== "archived" ? `<a class="btn btn-secondary" href="/prototype/agent.html" target="_blank" rel="noopener">${icon("spark", 14)}AI 接入</a>` : ""}
        ${project.can_activate ? `<button class="btn btn-primary" data-action="activate-project" data-testid="activate-project">${icon("play", 14)}启动项目</button>` : ""}
        ${project.status !== "archived" ? `<button class="btn btn-ghost" data-action="archive-project">${icon("archive", 14)}归档</button>` : ""}
      </div>
    </div>

    <div class="ws-summary">
      <div class="ws-summary-card"><div class="label">体检系统</div><div class="value">${systems.length}<small>个</small></div><div class="foot">标准范围 ≤ 5 个</div></div>
      <div class="ws-summary-card"><div class="label">核心表预算</div><div class="value">${project.scope.table_budget}<small>张</small></div><div class="foot">标准范围 50–100 张</div></div>
      <div class="ws-summary-card"><div class="label">数据模式</div><div class="value" style="font-size:16px">${esc(project.data_mode_label)}</div><div class="foot">CSV / SFTP 为一等接入</div></div>
      <div class="ws-summary-card"><div class="label">交付周期</div><div class="value">${days}<small>天</small></div><div class="foot">${fmtDate(project.start_date)} → ${fmtDate(project.end_date)}</div></div>
    </div>

    ${warnings.length ? `<div class="ws-warning" style="margin-top:14px" data-testid="scope-warnings">
      ${icon("alert", 16)}
      <div><strong>范围超出体检包标准</strong><ul>${warnings.map((warning) => `<li>${esc(warning.message)}</li>`).join("")}</ul></div>
    </div>` : ""}

    <div class="ws-detail-grid">
      <div>
        <section class="card">
          <div class="ws-card-pad">
            <div class="ws-card-head"><h2 class="ws-card-title">范围快照</h2><span class="ws-card-meta">创建时锁定 · ${fmtDateTime(project.scope.captured_at)}</span></div>
            <div class="ws-chips">
              ${systems.map((system) => `<span class="ws-chip"><strong>${esc(system.code)}</strong>${esc(system.name)}<span>${esc(system.domain)}</span></span>`).join("")}
            </div>
            <div class="ws-form-help" style="margin-top:12px">
              <span>${project.status === "draft" ? "启动前可修改范围；启动后范围冻结，仅负责人、结束日期和备注可改。" : "范围已冻结。变更范围需要新建项目或走变更流程。"}</span>
            </div>
          </div>
        </section>

        <section class="card">
          <div class="ws-card-pad">
            <div class="ws-card-head"><h2 class="ws-card-title">审计日志</h2><span class="ws-card-meta">共 ${state.audit.length} 条 · 本地保存</span></div>
            <ul class="ws-timeline" data-testid="audit-list">
              ${state.audit.length ? state.audit.map((event, index) => `<li class="${index === 0 ? "is-latest" : ""}">
                <time>${fmtDateTime(event.created_at)}</time>
                <div class="ws-audit-main">
                  <span class="ws-audit-action">${esc(ACTION_LABELS[event.action] || event.action)} · ${esc(event.actor)}</span>
                  <span class="ws-audit-detail">${esc(auditText(event))}</span>
                </div>
              </li>`).join("") : `<li><time>—</time><div class="ws-audit-main"><span class="ws-audit-detail">暂无审计记录</span></div></li>`}
            </ul>
          </div>
        </section>
      </div>

      <div>
        <section class="card">
          <div class="ws-card-pad">
            <div class="ws-card-head"><h2 class="ws-card-title">下一步</h2>${statusBadge(project.status)}</div>
            <div class="ws-next-step">${renderSteps(project)}</div>
            <div class="ws-form-help" style="margin-top:12px;display:block">${esc(project.next_step)}</div>
          </div>
        </section>

        <section class="card">
          <div class="ws-card-pad">
            <div class="ws-card-head"><h2 class="ws-card-title">项目信息</h2></div>
            <dl class="ws-kv-list">
              <div class="ws-kv"><dt>医院级别</dt><dd>${esc(project.hospital_level)}</dd></div>
              <div class="ws-kv"><dt>交付负责人</dt><dd>${esc(project.owner)}</dd></div>
              <div class="ws-kv"><dt>数据模式</dt><dd>${esc(project.data_mode_label)}</dd></div>
              <div class="ws-kv"><dt>规则目录</dt><dd>${esc(project.scope.catalog_version)} · 32 条</dd></div>
              <div class="ws-kv"><dt>创建时间</dt><dd>${fmtDateTime(project.created_at)}</dd></div>
              <div class="ws-kv"><dt>最后更新</dt><dd>${fmtDateTime(project.updated_at)}</dd></div>
            </dl>
            ${project.notes ? `<p class="ws-subtle" style="margin:12px 0 0;white-space:pre-wrap">${esc(project.notes)}</p>` : ""}
          </div>
        </section>

        <section class="card">
          <div class="ws-card-pad">
            <div class="ws-card-head"><h2 class="ws-card-title">交付原则</h2></div>
            <div class="ws-next-step">
              <div class="step"><span class="ws-step-dot">1</span><span>只接 5 个核心系统、50–100 张表，不做全院铺开。</span></div>
              <div class="step"><span class="ws-step-dot">2</span><span>CSV / Excel / SFTP 先走通，数据库只读账号是加分项。</span></div>
              <div class="step"><span class="ws-step-dot">3</span><span>报告只放 5 条重点问题，完整清单进附录。</span></div>
            </div>
          </div>
        </section>
      </div>
    </div>`;
}

async function loadDetail(id) {
  state.detailLoading = true;
  state.detailError = null;
  state.detail = null;
  state.audit = [];
  renderDetailPage();
  try {
    const [project, audit] = await Promise.all([
      api(`/api/projects/${encodeURIComponent(id)}`),
      api(`/api/projects/${encodeURIComponent(id)}/audit`),
    ]);
    state.detail = project;
    state.audit = audit.items;
    state.detailLoading = false;
  } catch (error) {
    state.detailLoading = false;
    state.detailError = error;
  }
  if (state.route.name === "detail" && state.route.id === id) renderDetailPage();
}

/* ---------------- 表单 ---------------- */

function systemOption(system, checked) {
  return `<label class="ws-system-option" title="${esc(system.domain)}">
    <input type="checkbox" name="systems" value="${esc(system.code)}" ${checked ? "checked" : ""}>
    <span class="ws-system-box">${icon("checkSmall", 9)}</span>
    <span class="ws-system-name">${esc(system.name)}</span>
    <span class="ws-system-code">${esc(system.code)}</span>
  </label>`;
}

function fieldError(name) {
  return `<span class="field-error" data-error-for="${esc(name)}"></span>`;
}

function openProjectForm(project = null) {
  if (!state.meta) {
    showToast("系统配置未加载，请刷新页面后重试", "error");
    return;
  }
  state.modal = { type: "project-form", project };
  renderModal();
}

function formModal(project) {
  const editing = Boolean(project);
  const selected = new Set(project ? project.scope.systems.map((system) => system.code) : ["HIS", "EMR", "LIS", "HDR", "PACS"]);
  const meta = state.meta;
  if (!meta) return `<div class="modal-overlay"></div>`;
  return `
    <div class="modal-overlay" data-action="close-modal"></div>
    <section class="modal is-wide" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
      <form id="projectForm" data-testid="project-form" novalidate>
        <div class="modal-head">
          <div>
            <h2 class="modal-title" id="modalTitle">${editing ? "编辑体检项目" : "新建体检项目"}</h2>
            <p class="modal-sub">${editing ? "启动后范围会冻结，请在启动前确认清楚。" : "先锁定范围，再进入数据接入。标 * 为必填。"}</p>
          </div>
          <button type="button" class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 16)}</button>
        </div>
        <div class="modal-body">
          <div class="form-grid">
            <div class="field">
              <label for="hospitalName">医院名称 *</label>
              <input class="input" id="hospitalName" name="hospital_name" required maxlength="80" value="${esc(project?.hospital_name || "")}" placeholder="例如：鲁中医科大学附属医院">
              ${fieldError("hospital_name")}
            </div>
            <div class="field">
              <label for="hospitalLevel">医院级别 *</label>
              <select class="select" id="hospitalLevel" name="hospital_level" required>
                ${meta.hospital_levels.map((level) => `<option value="${esc(level)}" ${project?.hospital_level === level ? "selected" : ""}>${esc(level)}</option>`).join("")}
              </select>
              ${fieldError("hospital_level")}
            </div>
            <div class="field">
              <label for="owner">交付负责人 *</label>
              <input class="input" id="owner" name="owner" required maxlength="40" value="${esc(project?.owner || state.operator)}">
              ${fieldError("owner")}
            </div>
            <div class="field">
              <label for="dataMode">数据模式 *</label>
              <select class="select" id="dataMode" name="data_mode" required>
                ${meta.data_modes.map((mode) => `<option value="${esc(mode.value)}" ${project?.data_mode === mode.value ? "selected" : ""}>${esc(mode.label)}</option>`).join("")}
              </select>
              ${fieldError("data_mode")}
            </div>
            <div class="field">
              <label for="startDate">开始日期 *</label>
              <input class="input" type="date" id="startDate" name="start_date" required value="${esc(project?.start_date || todayISO(0))}">
              ${fieldError("start_date")}
            </div>
            <div class="field">
              <label for="endDate">结束日期 *</label>
              <input class="input" type="date" id="endDate" name="end_date" required value="${esc(project?.end_date || todayISO(11))}">
              ${fieldError("end_date")}
            </div>
            <div class="field">
              <label for="tableBudget">核心表数量 *</label>
              <input class="input" type="number" id="tableBudget" name="table_budget" required min="1" max="500" value="${project?.scope.table_budget ?? 80}">
              <span class="field-hint">标准范围 50–100 张；超出会提示但不阻止创建。</span>
              ${fieldError("table_budget")}
            </div>
            <div class="field">
              <label>规则目录</label>
              <input class="input" value="${esc(meta.catalog_version)} · 20 条通用 + 12 条病案/医保" disabled>
              <span class="field-hint">v0 客户不可编辑规则。</span>
            </div>

            <div class="field is-full">
              <fieldset class="ws-fieldset">
                <legend>体检范围 *（选择核心系统）</legend>
                <div class="ws-systems" id="systemOptions">
                  ${meta.systems.map((system) => systemOption(system, selected.has(system.code))).join("")}
                </div>
                <div class="ws-form-help">
                  <span id="systemCount"></span>
                  <span>第一版建议 5 个系统以内</span>
                </div>
                <div id="scopePreview" style="margin-top:8px"></div>
                ${fieldError("systems")}
              </fieldset>
            </div>

            <div class="field is-full">
              <label for="notes">备注</label>
              <textarea class="input" id="notes" name="notes" rows="2" maxlength="500" style="min-height:62px;padding:8px 9px;resize:vertical" placeholder="例如：PACS 审批可能超期，先做 HIS/EMR/LIS/病案。">${esc(project?.notes || "")}</textarea>
              ${fieldError("notes")}
            </div>
          </div>
        </div>
        <div class="modal-foot">
          <span class="left ws-subtle">${editing ? "修改会写入审计日志" : "创建后状态为「待启动」"}</span>
          <button type="button" class="btn btn-secondary" data-action="close-modal">取消</button>
          <button type="submit" class="btn btn-primary" data-testid="submit-project">${editing ? "保存修改" : "创建项目"}</button>
        </div>
      </form>
    </section>`;
}

function activateModal(project) {
  return `
    <div class="modal-overlay" data-action="close-modal"></div>
    <section class="modal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
      <div class="modal-head">
        <div>
          <h2 class="modal-title" id="modalTitle">启动体检项目</h2>
          <p class="modal-sub">${esc(project.hospital_name)} · ${esc(project.id)}</p>
        </div>
        <button type="button" class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 16)}</button>
      </div>
      <div class="modal-body">
        <p style="margin:0;font-size:13px">启动后，体检范围会冻结。后续只能修改负责人、结束日期和备注；如需变更范围，应新建项目或走变更流程。</p>
        <ul class="ws-confirm-list">
          ${project.warnings.map((warning) => `<li>${esc(warning.message)}</li>`).join("")}
        </ul>
        <label class="ws-check">
          <input type="checkbox" id="ackWarnings" data-testid="ack-warnings">
          <span>我已确认以上范围提示，仍要按当前范围启动。该确认会写入审计日志。</span>
        </label>
        <div class="field-error" id="activateError"></div>
      </div>
      <div class="modal-foot">
        <span class="left"></span>
        <button type="button" class="btn btn-secondary" data-action="close-modal">取消</button>
        <button type="button" class="btn btn-primary" data-action="confirm-activate" data-testid="confirm-activate">确认启动</button>
      </div>
    </section>`;
}

function renderModal() {
  const root = document.getElementById("modalRoot");
  document.body.style.overflow = state.modal ? "hidden" : "";
  if (!state.modal) {
    root.innerHTML = "";
    return;
  }
  if (state.modal.type === "project-form") {
    root.innerHTML = formModal(state.modal.project);
    updateScopePreview();
    const first = root.querySelector("input, select, textarea");
    if (first) first.focus();
  } else if (state.modal.type === "activate") {
    root.innerHTML = activateModal(state.modal.project);
    const check = document.getElementById("ackWarnings");
    if (check) check.focus();
  }
}

function closeModal() {
  state.modal = null;
  renderModal();
}

function collectForm(form) {
  const data = new FormData(form);
  return {
    hospital_name: String(data.get("hospital_name") || "").trim(),
    hospital_level: String(data.get("hospital_level") || ""),
    owner: String(data.get("owner") || "").trim(),
    start_date: String(data.get("start_date") || ""),
    end_date: String(data.get("end_date") || ""),
    data_mode: String(data.get("data_mode") || ""),
    systems: data.getAll("systems").map(String),
    table_budget: Number(data.get("table_budget") || 0),
    notes: String(data.get("notes") || "").trim(),
  };
}

function updateScopePreview() {
  const form = document.getElementById("projectForm");
  const preview = document.getElementById("scopePreview");
  const counter = document.getElementById("systemCount");
  if (!form || !preview || !counter) return;
  const values = collectForm(form);
  const over = values.systems.length > 5;
  counter.innerHTML = `已选 <strong>${values.systems.length}</strong> 个系统${over ? " · 超出标准范围" : ""}`;
  counter.classList.toggle("is-warn", over);
  const warnings = scopeWarningsPreview(values);
  preview.innerHTML = warnings.length
    ? `<div class="ws-warning">${icon("alert", 16)}<div><strong>范围超出标准</strong><ul>${warnings.map((warning) => `<li>${esc(warning)}</li>`).join("")}</ul><div class="ws-subtle" style="margin-top:5px">可以继续创建，但启动时需要二次确认。</div></div></div>`
    : `<span class="ws-subtle">范围在标准内：5 个系统以内、50–100 张表、2 周以内。</span>`;
}

function clearFieldErrors(form) {
  form.querySelectorAll(".field-error").forEach((node) => {
    node.textContent = "";
  });
}

function showFieldErrors(form, fields) {
  Object.entries(fields || {}).forEach(([name, message]) => {
    const node = form.querySelector(`[data-error-for="${name}"]`);
    if (node) node.textContent = message;
  });
  const first = form.querySelector(".field-error:not(:empty)");
  if (first) {
    const input = first.closest(".field")?.querySelector("input, select, textarea");
    if (input) input.focus();
  }
}

function validateForm(values) {
  const fields = {};
  if (values.hospital_name.length < 2) fields.hospital_name = "请填写医院名称，至少 2 个字符";
  if (!values.owner) fields.owner = "请填写交付负责人";
  if (!values.start_date) fields.start_date = "请选择开始日期";
  if (!values.end_date) fields.end_date = "请选择结束日期";
  if (values.start_date && values.end_date && values.end_date < values.start_date) {
    fields.end_date = "结束日期不能早于开始日期";
  }
  if (!values.systems.length) fields.systems = "至少选择 1 个核心系统";
  if (!values.table_budget || values.table_budget < 1) fields.table_budget = "请填写核心表数量";
  return fields;
}

async function submitProjectForm(form) {
  clearFieldErrors(form);
  const values = collectForm(form);
  const clientErrors = validateForm(values);
  if (Object.keys(clientErrors).length) {
    showFieldErrors(form, clientErrors);
    return;
  }
  const button = form.querySelector('button[type="submit"]');
  const original = button.textContent;
  button.disabled = true;
  button.textContent = "保存中…";
  const editing = state.modal?.project;
  try {
    if (editing) {
      const updated = await api(`/api/projects/${encodeURIComponent(editing.id)}`, {
        method: "PATCH",
        body: values,
      });
      closeModal();
      showToast(`已保存 ${updated.id}`);
      await loadDetail(updated.id);
    } else {
      const created = await api("/api/projects", { method: "POST", body: values });
      closeModal();
      showToast(`项目已创建 · ${created.id}`);
      if (state.route.name === "list") await loadProjects();
      location.hash = `#/projects/${encodeURIComponent(created.id)}`;
    }
  } catch (error) {
    button.disabled = false;
    button.textContent = original;
    if (error.error?.fields) {
      showFieldErrors(form, error.error.fields);
      showToast(error.message, "error");
    } else {
      showToast(error.message || "保存失败", "error");
    }
  }
}

/* ---------------- 操作 ---------------- */

async function activateProject(project, acknowledge) {
  try {
    const updated = await api(`/api/projects/${encodeURIComponent(project.id)}/activate`, {
      method: "POST",
      body: { acknowledge_warnings: Boolean(acknowledge) },
    });
    closeModal();
    showToast("项目已启动，范围已冻结");
    await loadDetail(updated.id);
    loadProjects();
  } catch (error) {
    const box = document.getElementById("activateError");
    if (box) box.textContent = error.message;
    else showToast(error.message, "error");
  }
}

function requestActivate(project) {
  if (project.warnings.length) {
    state.modal = { type: "activate", project };
    renderModal();
    return;
  }
  if (window.confirm(`确认启动「${project.hospital_name}」？启动后范围将冻结。`)) {
    activateProject(project, false);
  }
}

async function archiveProject(project) {
  if (!window.confirm(`确认归档「${project.hospital_name}」？归档后项目只读。`)) return;
  try {
    const updated = await api(`/api/projects/${encodeURIComponent(project.id)}/archive`, { method: "POST" });
    showToast("项目已归档");
    await loadDetail(updated.id);
    loadProjects();
  } catch (error) {
    showToast(error.message, "error");
  }
}

/* ---------------- 路由与事件 ---------------- */

function handleRoute() {
  const hash = location.hash || "#/projects";
  const match = hash.match(/^#\/projects\/([^/]+)$/);
  if (match) {
    const id = decodeURIComponent(match[1]);
    state.route = { name: "detail", id };
    loadDetail(id);
    return;
  }
  state.route = { name: "list", id: null };
  if (!document.getElementById("projectRows")) renderListPage();
  loadProjects();
}

document.addEventListener("click", async (event) => {
  const target = event.target.closest("[data-action]");
  if (!target) return;
  const action = target.dataset.action;
  if (action === "new-project") {
    openProjectForm();
  } else if (action === "refresh") {
    loadProjects();
  } else if (action === "filter-status") {
    state.status = target.dataset.status || "";
    state.loading = true;
    paintList();
    loadProjects();
  } else if (action === "clear-filters") {
    state.query = "";
    state.status = "";
    const input = document.querySelector('[data-input="project-query"]');
    if (input) input.value = "";
    loadProjects();
  } else if (action === "open-project") {
    location.hash = `#/projects/${encodeURIComponent(target.dataset.id)}`;
  } else if (action === "retry-detail") {
    loadDetail(state.route.id);
  } else if (action === "edit-project") {
    openProjectForm(state.detail);
  } else if (action === "activate-project") {
    requestActivate(state.detail);
  } else if (action === "archive-project") {
    archiveProject(state.detail);
  } else if (action === "close-modal") {
    closeModal();
  } else if (action === "confirm-activate") {
    const check = document.getElementById("ackWarnings");
    const box = document.getElementById("activateError");
    if (!check?.checked) {
      if (box) box.textContent = "请先勾选确认，再启动项目";
      return;
    }
    activateProject(state.modal.project, true);
  }
});

document.addEventListener("submit", (event) => {
  if (event.target.id === "projectForm") {
    event.preventDefault();
    submitProjectForm(event.target);
  }
});

document.addEventListener("input", (event) => {
  if (event.target.matches('[data-input="project-query"]')) {
    state.query = event.target.value;
    clearTimeout(state.searchTimer);
    state.searchTimer = setTimeout(loadProjects, 260);
  } else if (event.target.id === "operator") {
    setOperator(event.target.value);
  } else if (event.target.closest("#projectForm")) {
    updateScopePreview();
  }
});

document.addEventListener("change", (event) => {
  if (event.target.closest("#projectForm")) updateScopePreview();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && state.modal) closeModal();
  if (event.key === "Enter" && event.target.matches("tr[data-action='open-project']")) {
    location.hash = `#/projects/${encodeURIComponent(event.target.dataset.id)}`;
  }
});

async function init() {
  const operatorInput = document.getElementById("operator");
  operatorInput.value = state.operator;
  setOperator(state.operator);
  try {
    state.meta = await api("/api/meta");
  } catch (error) {
    state.meta = null;
    showToast("无法读取系统配置，请确认后端已启动", "error");
  }
  window.addEventListener("hashchange", handleRoute);
  if (!location.hash) history.replaceState(null, "", "#/projects");
  handleRoute();
}

init();
