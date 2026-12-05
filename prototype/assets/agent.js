/* 澄源 · 接入助手（AI-native 交互原型）
 * 纯前端脚本演示：不调用真实模型，工具结果与医院数据均为合成演示。
 */

const state = {
  stage: "idle",
  busy: false,
  traceCount: 0,
  projectCreated: false,
  sourcesRegistered: false,
  previewed: false,
  assetsCreated: false,
};

const PROJECT = {
  id: "CKP-20261205-004",
  hospital: "平阴县人民医院",
  level: "二级甲等",
  owner: "李工",
  start: "2026-12-08",
  end: "2026-12-19",
  days: 12,
  budget: 80,
  mode: "文件 + SFTP",
  systems: [
    ["HIS", "医院信息系统"],
    ["EMR", "电子病历"],
    ["LIS", "检验系统"],
    ["HDR", "病案首页"],
    ["YB", "医保结算"],
  ],
};

const CHIPS = {
  idle: [
    "平阴县人民医院，二甲，HIS/EMR/LIS 有脱敏 CSV，病案和医保走 SFTP",
    "先接一家三甲医院的 HIS / EMR / LIS",
  ],
  intent: ["确认并创建", "PACS 也加上", "把表数量改成 60"],
  project: ["登记数据源", "先看看字段"],
  sources: ["预览 CSV 字段", "只接 CSV，不接 SFTP"],
  preview: ["按建议生成资产", "先看低置信字段"],
  assets: ["开始扫描", "生成接入小结"],
};

const $ = (selector, root = document) => root.querySelector(selector);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function icon(name, size = 14) {
  const paths = {
    spark: '<path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3Z"/><path d="m18 16 .7 2.3L21 19l-2.3.7L18 22l-.7-2.3L15 19l2.3-.7L18 16Z"/>',
    check: '<path d="M4 12.5 9 17l11-11"/>',
    alert: '<path d="M12 4 3 20h18L12 4Z"/><path d="M12 9v5M12 17h.01"/>',
    database: '<ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/><path d="M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
    file: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/>',
    folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
    arrow: '<path d="M4 12h15M14 7l5 5-5 5"/>',
    shield: '<path d="M12 3 5 6v5c0 4.2 2.9 7.6 7 9 4.1-1.4 7-4.8 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
    table: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M9 4v16"/>',
    bolt: '<path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z"/>',
  };
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] || paths.spark}</svg>`;
}

function showToast(message) {
  const root = $("#toastRoot");
  root.innerHTML = `<div class="toast">${icon("check", 16)}<span>${esc(message)}</span></div>`;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => {
    root.innerHTML = "";
  }, 3200);
}

function scrollChat() {
  const box = $("#chatScroll");
  box.scrollTop = box.scrollHeight;
}

function addUser(text) {
  const el = document.createElement("div");
  el.className = "msg is-user";
  el.innerHTML = `
    <div class="msg-avatar">李</div>
    <div class="msg-main">
      <span class="msg-name">你</span>
      <div class="msg-bubble"><p>${esc(text).replaceAll("\n", "<br>")}</p></div>
    </div>`;
  $("#chatScroll").append(el);
  scrollChat();
}

function addTyping() {
  const el = document.createElement("div");
  el.className = "msg";
  el.innerHTML = `
    <div class="msg-avatar">澄</div>
    <div class="msg-main">
      <span class="msg-name">接入助手</span>
      <div class="msg-bubble"><span class="typing"><i></i><i></i><i></i></span></div>
    </div>`;
  $("#chatScroll").append(el);
  scrollChat();
  return el;
}

function addAssistant(html, tools = []) {
  const el = document.createElement("div");
  el.className = "msg";
  const chips = tools.length
    ? `<div class="msg-tools">${tools
        .map(
          (tool) =>
            `<span class="msg-tool-chip">${icon("bolt", 9)}${esc(tool)}</span>`
        )
        .join("")}</div>`
    : "";
  el.innerHTML = `
    <div class="msg-avatar">澄</div>
    <div class="msg-main">
      <span class="msg-name">接入助手</span>
      <div class="msg-bubble">${html}${chips}</div>
    </div>`;
  $("#chatScroll").append(el);
  scrollChat();
  return el;
}

async function say(html, { tools = [], delay = 520 } = {}) {
  const typing = addTyping();
  await sleep(delay);
  typing.remove();
  return addAssistant(html, tools);
}

function renderChips() {
  const chips = CHIPS[state.stage] || [];
  $("#quickChips").innerHTML = chips
    .map(
      (chip) =>
        `<button class="composer-chip" type="button" data-action="quick" data-text="${esc(chip)}">${esc(chip)}</button>`
    )
    .join("");
}

function updateContext(title, meta) {
  $("#contextTitle").textContent = title;
  $("#contextMeta").textContent = meta;
}

/* ---------------- 工具轨迹 ---------------- */

async function tool(name, kind, summary, args, result, latency = 180) {
  state.traceCount += 1;
  $("#traceCount").textContent = `${state.traceCount} 次`;
  const empty = $(".trace-empty");
  if (empty) empty.remove();

  const item = document.createElement("div");
  item.className = "trace-item is-running";
  item.innerHTML = `
    <div class="trace-top">
      <span class="trace-name">${esc(name)}</span>
      <span class="trace-kind ${kind === "write" ? "is-write" : "is-read"}">${kind === "write" ? "写入" : "读取"}</span>
      <span class="trace-latency">…</span>
    </div>
    <p class="trace-summary">执行中…</p>
    <details>
      <summary>参数与结果</summary>
      <pre>${esc(JSON.stringify({ args, result }, null, 2))}</pre>
    </details>`;
  $("#traceList").append(item);
  $("#traceList").scrollTop = $("#traceList").scrollHeight;

  await sleep(Math.min(820, latency + 260));
  item.classList.remove("is-running");
  item.classList.add("is-done");
  $(".trace-latency", item).textContent = `${latency}ms`;
  $(".trace-summary", item).textContent = summary;
  $("#traceList").scrollTop = $("#traceList").scrollHeight;
}

/* ---------------- 画布 ---------------- */

function emptyCanvas() {
  return `
    <div class="canvas-empty">
      <div class="canvas-empty-card">
        <div class="canvas-empty-icon">${icon("spark", 24)}</div>
        <h2>先描述你要接入什么</h2>
        <p>助手会先把意图拆成医院、系统、数据源和范围，再调用工具创建项目。每一步写入都需要你确认。</p>
        <div class="canvas-empty-steps">
          <span>意图</span><span>工具</span><span>确认</span><span>资产</span>
        </div>
      </div>
    </div>`;
}

function planArtifact() {
  return `
    <article class="artifact">
      <div class="artifact-head">
        <div>
          <p class="artifact-kicker">接入方案 · 未写入</p>
          <h2 class="artifact-title">${PROJECT.hospital}</h2>
          <p class="artifact-sub">${PROJECT.level} · ${PROJECT.owner} · ${PROJECT.start} → ${PROJECT.end}</p>
        </div>
        <span class="badge badge-amber">待确认</span>
      </div>
      <div class="artifact-grid">
        <div class="artifact-stat"><span>系统</span><strong>${PROJECT.systems.length}<small>个</small></strong></div>
        <div class="artifact-stat"><span>核心表</span><strong>${PROJECT.budget}<small>张</small></strong></div>
        <div class="artifact-stat"><span>周期</span><strong>${PROJECT.days}<small>天</small></strong></div>
        <div class="artifact-stat"><span>接入</span><strong style="font-size:11px">CSV + SFTP</strong></div>
      </div>
      <div class="artifact-body">
        <div class="system-row">
          ${PROJECT.systems.map(([code, name]) => `<span class="system-pill"><strong>${code}</strong>${name}</span>`).join("")}
        </div>
        <div class="artifact-row" style="margin-top:8px">
          <div class="artifact-row-main">${icon("folder", 15)}<span><strong>HIS / EMR / LIS 脱敏 CSV</strong><span>目录 · 8 个文件 · UTF-8 / GBK</span></span></div>
          <span class="badge badge-quiet">待登记</span>
        </div>
        <div class="artifact-row">
          <div class="artifact-row-main">${icon("database", 15)}<span><strong>病案首页 / 医保结算 SFTP</strong><span>sftp://10.20.8.14 · 3 个文件</span></span></div>
          <span class="badge badge-quiet">待登记</span>
        </div>
      </div>
    </article>`;
}

function projectArtifact() {
  return `
    <article class="artifact">
      <div class="artifact-head">
        <div>
          <p class="artifact-kicker">体检项目</p>
          <h2 class="artifact-title">${PROJECT.hospital}</h2>
          <p class="artifact-sub">${PROJECT.id} · ${PROJECT.level} · 负责人 ${PROJECT.owner}</p>
        </div>
        <span class="badge badge-green">已创建</span>
      </div>
      <div class="artifact-grid">
        <div class="artifact-stat"><span>系统</span><strong>${PROJECT.systems.length}<small>个</small></strong></div>
        <div class="artifact-stat"><span>核心表</span><strong>${PROJECT.budget}<small>张</small></strong></div>
        <div class="artifact-stat"><span>周期</span><strong>${PROJECT.days}<small>天</small></strong></div>
        <div class="artifact-stat"><span>状态</span><strong style="font-size:11px">draft</strong></div>
      </div>
      <div class="artifact-body">
        <div class="system-row">
          ${PROJECT.systems.map(([code, name]) => `<span class="system-pill"><strong>${code}</strong>${name}</span>`).join("")}
        </div>
      </div>
    </article>`;
}

function sourcesArtifact() {
  return `
    <article class="artifact">
      <div class="artifact-head">
        <div>
          <p class="artifact-kicker">数据源</p>
          <h2 class="artifact-title">2 个数据源 · 11 个文件</h2>
          <p class="artifact-sub">原始文件未落盘，只登记元数据与访问方式</p>
        </div>
        <span class="badge badge-green">已登记</span>
      </div>
      <div class="artifact-body">
        <div class="sources-grid">
          <div class="source-card">
            <div class="source-card-head">
              <span class="source-type">${icon("folder", 14)}CSV 目录</span>
              <span class="badge badge-blue">只读</span>
            </div>
            <p>HIS / EMR / LIS 脱敏导出，目录按系统分文件夹。</p>
            <div class="source-files">
              <span class="source-file">PATIENT_MASTER.csv</span>
              <span class="source-file">VISIT.csv</span>
              <span class="source-file">LAB_RESULT.csv</span>
              <span class="source-file">+5</span>
            </div>
          </div>
          <div class="source-card">
            <div class="source-card-head">
              <span class="source-type">${icon("database", 14)}SFTP</span>
              <span class="badge badge-blue">只读</span>
            </div>
            <p>病案首页与医保结算上报文件，每日 02:00 生成。</p>
            <div class="source-files">
              <span class="source-file">HDR_202611.csv</span>
              <span class="source-file">SETTLE_202611.csv</span>
              <span class="source-file">+1</span>
            </div>
          </div>
        </div>
      </div>
    </article>`;
}

function previewArtifact() {
  return `
    <article class="artifact">
      <div class="artifact-head">
        <div>
          <p class="artifact-kicker">字段预览</p>
          <h2 class="artifact-title">PATIENT_MASTER.csv</h2>
          <p class="artifact-sub">12,480 行 · 18 字段 · 预览前 20 行 · 敏感值已掩码</p>
        </div>
        <span class="badge badge-blue">只读</span>
      </div>
      <div class="preview-table">
        <table>
          <thead>
            <tr><th>PATIENT_ID</th><th>NAME</th><th>GENDER</th><th>BIRTH_DATE</th><th>ID_CARD</th><th>PHONE</th><th>ADDRESS</th></tr>
          </thead>
          <tbody>
            <tr><td>P00014821</td><td class="mask">张*</td><td>女</td><td>1962-04-18</td><td class="mask">3701**********2418</td><td class="mask">138****2201</td><td class="mask">平阴县**街道**号</td></tr>
            <tr><td>P00014822</td><td class="mask">李**</td><td>男</td><td>1978-11-02</td><td class="mask">3701**********6033</td><td class="mask">139****8876</td><td class="mask">平阴县**镇**村</td></tr>
            <tr><td>P00014823</td><td class="mask">王*</td><td>女</td><td>1990-07-25</td><td class="mask">3701**********1129</td><td class="mask">151****3042</td><td class="mask">平阴县**小区**</td></tr>
          </tbody>
        </table>
      </div>
      <div class="artifact-body">
        <div class="mapping-list">
          <div class="mapping-row"><code>PATIENT_ID</code><span class="mapping-arrow">→</span><span class="mapping-target">患者主索引</span><span class="confidence is-high">高置信 98%</span></div>
          <div class="mapping-row"><code>NAME</code><span class="mapping-arrow">→</span><span class="mapping-target">患者姓名（脱敏）</span><span class="confidence is-high">高置信 96%</span></div>
          <div class="mapping-row"><code>ID_CARD</code><span class="mapping-arrow">→</span><span class="mapping-target">身份证号（脱敏）</span><span class="confidence is-high">高置信 99%</span></div>
          <div class="mapping-row"><code>PHONE</code><span class="mapping-arrow">→</span><span class="mapping-target">手机号（脱敏）</span><span class="confidence is-mid">待确认 82%</span></div>
          <div class="mapping-row"><code>ADDRESS</code><span class="mapping-arrow">→</span><span class="mapping-target">家庭住址（脱敏）</span><span class="confidence is-mid">待确认 78%</span></div>
        </div>
        <p class="artifact-sub" style="margin:7px 0 0">18 个字段中 16 个高置信、2 个需人工确认；低置信字段不会自动进入资产。</p>
      </div>
    </article>`;
}

function assetsArtifact() {
  const assets = [
    ["PATIENT_MASTER", "患者主索引", "18 字段"],
    ["VISIT", "就诊记录", "24 字段"],
    ["ORDERS", "医嘱", "31 字段"],
    ["LAB_RESULT", "检验结果", "22 字段"],
    ["HDR_202611", "病案首页", "46 字段"],
    ["SETTLE_202611", "医保结算", "38 字段"],
  ];
  return `
    <article class="artifact">
      <div class="artifact-head">
        <div>
          <p class="artifact-kicker">资产快照</p>
          <h2 class="artifact-title">11 张表 · 1,842 个字段</h2>
          <p class="artifact-sub">来源 2 个 · 规则目录 v0.1 · 未持久化原始样例</p>
        </div>
        <span class="badge badge-green">已生成</span>
      </div>
      <div class="artifact-grid">
        <div class="artifact-stat"><span>资产表</span><strong>11<small>张</small></strong></div>
        <div class="artifact-stat"><span>字段</span><strong>1,842<small>个</small></strong></div>
        <div class="artifact-stat"><span>敏感字段</span><strong>216<small>个</small></strong></div>
        <div class="artifact-stat"><span>原始样例</span><strong>0<small>条</small></strong></div>
      </div>
      <div class="artifact-body">
        <div class="asset-list">
          ${assets
            .map(
              ([table, name, fields]) =>
                `<div class="asset-item"><span><strong>${table}</strong><br><span>${name}</span></span><span>${fields}</span></div>`
            )
            .join("")}
        </div>
        <p class="artifact-sub" style="margin:7px 0 0">还有 5 张表未展示 · 全部资产可在项目工作区筛选和搜索。</p>
      </div>
    </article>`;
}

function renderCanvas() {
  const body = $("#canvasBody");
  if (!state.projectCreated) {
    body.innerHTML = state.stage === "intent" ? `<div class="canvas-inner">${planArtifact()}</div>` : emptyCanvas();
    $("#canvasStatus").textContent = state.stage === "intent" ? "接入方案待确认" : "等待接入意图";
    return;
  }

  const parts = [projectArtifact()];
  if (state.sourcesRegistered) parts.push(sourcesArtifact());
  if (state.previewed) parts.push(previewArtifact());
  if (state.assetsCreated) parts.push(assetsArtifact());
  const next = state.assetsCreated
    ? `<div class="canvas-next">
        <div><strong>下一步：运行 32 条规则扫描</strong><span>预计 6–12 分钟 · 11 张表 / 1,842 字段</span></div>
        <button class="btn btn-primary btn-sm" data-action="scan">开始扫描</button>
      </div>`
    : "";
  $("#canvasStatus").textContent = state.assetsCreated
    ? "资产已生成 · 可进入扫描"
    : state.previewed
      ? "字段映射待确认"
      : state.sourcesRegistered
        ? "数据源已登记"
        : "项目已创建 · 待接入数据源";
  body.innerHTML = `<div class="canvas-inner">${parts.join("")}${next}</div>`;
  requestAnimationFrame(() => {
    body.scrollTo({ top: body.scrollHeight, behavior: "smooth" });
  });
}

/* ---------------- 对话流程 ---------------- */

function intentCard() {
  return `
    <p>我理解的目标是：给 <strong>${PROJECT.hospital}</strong> 做一次 2 周数据治理体检，先接 5 个系统、80 张核心表。</p>
    <div class="intent-card">
      <div class="intent-head">${icon("spark", 12)}<strong>意图解析</strong><span>· 3 个待确认项</span></div>
      <div class="intent-grid">
        <div class="intent-slot"><span>医院</span><strong>${PROJECT.hospital}</strong></div>
        <div class="intent-slot"><span>级别</span><strong>${PROJECT.level}</strong></div>
        <div class="intent-slot"><span>周期</span><strong>${PROJECT.start.slice(5)} → ${PROJECT.end.slice(5)}</strong></div>
        <div class="intent-slot"><span>负责人</span><strong>${PROJECT.owner}</strong></div>
        <div class="intent-slot is-wide"><span>系统范围</span><div class="intent-chips">${PROJECT.systems.map(([code]) => `<span class="intent-chip">${code}</span>`).join("")}</div></div>
        <div class="intent-slot is-wide"><span>数据源</span><strong style="font-size:10px">CSV 目录（8 个文件）+ SFTP（3 个文件）</strong></div>
      </div>
      <div class="intent-warning">${icon("alert", 12)}PACS 未纳入本次范围；5 个系统 / 80 张表 / 12 天均在标准内。</div>
      <div class="intent-foot">
        <small>写入前需要确认，创建后可继续登记数据源</small>
        <button class="btn btn-primary btn-sm" data-action="create-project">确认并创建草稿</button>
      </div>
    </div>`;
}

function gateCard() {
  return `
    <p>准备写入一个草稿项目。范围会作为快照保存，启动后才冻结。</p>
    <div class="gate-card">
      <div class="gate-title">${icon("shield", 13)}写入确认 · 需要你点头</div>
      <ul class="gate-list">
        <li><span>项目</span><strong>${PROJECT.hospital}</strong></li>
        <li><span>范围</span><strong>5 系统 / 80 表 / 12 天</strong></li>
        <li><span>状态</span><strong>draft</strong></li>
        <li><span>审计 actor</span><strong>你 + MCP Agent</strong></li>
      </ul>
      <div class="gate-actions">
        <button class="btn btn-primary btn-sm" data-action="confirm-create">确认创建</button>
        <button class="btn btn-secondary btn-sm" data-action="adjust">先调整</button>
      </div>
      <div class="gate-note">确认后调用 create_checkup_project，返回项目编号；不会读取任何数据。</div>
    </div>`;
}

async function runIntent(text) {
  state.stage = "intent";
  renderChips();
  renderCanvas();
  updateContext(PROJECT.hospital, "接入方案待确认 · 尚未写入");
  await tool(
    "get_platform_manifest",
    "read",
    "18 个系统 · 标准范围 5 系统 / 50–100 表 / 14 天",
    {},
    { systems: 18, max_systems: 5, min_tables: 50, max_tables: 100, max_days: 14 },
    126
  );
  await say(intentCard(), { tools: ["get_platform_manifest", "意图解析"], delay: 600 });
}

async function openGate() {
  state.stage = "intent";
  updateContext(PROJECT.hospital, "等待确认创建草稿");
  await say(gateCard(), { tools: ["等待写入确认"], delay: 420 });
}

async function confirmCreate() {
  state.stage = "project";
  renderChips();
  await tool(
    "create_checkup_project",
    "write",
    `${PROJECT.id} · draft · 5 个系统 / 80 张表`,
    {
      hospital_name: PROJECT.hospital,
      hospital_level: PROJECT.level,
      owner: PROJECT.owner,
      start_date: PROJECT.start,
      end_date: PROJECT.end,
      data_mode: "mixed",
      systems: PROJECT.systems.map(([code]) => code),
      table_budget: PROJECT.budget,
    },
    { id: PROJECT.id, status: "draft", warnings: [] },
    214
  );
  state.projectCreated = true;
  updateContext(PROJECT.hospital, `${PROJECT.id} · 数据接入`);
  renderCanvas();
  await say(
    `<p>项目 <strong>${PROJECT.id}</strong> 已创建，范围快照已记录，当前是 <strong>draft</strong>。</p>
     <p>下一步把两类数据源挂上来：CSV 目录和 SFTP。原始文件只读元数据和前 20 行，不落盘。</p>
     <div class="msg-actions"><button class="btn btn-primary btn-sm" data-action="register-sources">登记 2 个数据源 ${icon("arrow", 12)}</button></div>`,
    { tools: ["create_checkup_project"], delay: 620 }
  );
}

async function registerSources() {
  state.stage = "sources";
  state.sourcesRegistered = true;
  renderChips();
  await tool(
    "register_source",
    "write",
    "SRC-001 · CSV 目录 · 8 个文件 · UTF-8/GBK 自动识别",
    { project_id: PROJECT.id, kind: "csv_directory", path: "/incoming/his_emr_lis" },
    { source_id: "SRC-001", files: 8 },
    168
  );
  await tool(
    "register_source",
    "write",
    "SRC-002 · SFTP · 3 个文件 · 只读账号",
    { project_id: PROJECT.id, kind: "sftp", host: "10.20.8.14", path: "/report/202611" },
    { source_id: "SRC-002", files: 3 },
    192
  );
  renderCanvas();
  await say(
    `<p>两个数据源已登记，凭据只在本次会话使用，不写入项目配置。</p>
     <p>要现在预览字段吗？我先读 <strong>PATIENT_MASTER.csv</strong> 的前 20 行，并给出字段映射建议。</p>
     <div class="msg-actions"><button class="btn btn-primary btn-sm" data-action="preview-sources">预览字段与映射 ${icon("arrow", 12)}</button></div>`,
    { tools: ["register_source ×2"], delay: 640 }
  );
}

async function previewSources() {
  state.stage = "preview";
  state.previewed = true;
  renderChips();
  await tool(
    "preview_source",
    "read",
    "PATIENT_MASTER.csv · 18 字段 · 前 20 行 · 敏感值已掩码",
    { source_id: "SRC-001", file: "PATIENT_MASTER.csv", rows: 20 },
    { fields: 18, row_count: 12480, masked: true },
    318
  );
  await tool(
    "suggest_field_mapping",
    "read",
    "18 个建议 · 16 个高置信 · 2 个待确认",
    { asset: "PATIENT_MASTER", catalog: "medical-v0.1" },
    { suggestions: 18, high_confidence: 16, needs_review: 2 },
    146
  );
  renderCanvas();
  await say(
    `<p>字段预览完成。18 个字段里 16 个能高置信映射，<strong>PHONE</strong> 和 <strong>ADDRESS</strong> 需要你确认。</p>
     <p>低置信字段不会自动进入资产；确认后只生成元数据，不保存原始样例。</p>
     <div class="msg-actions"><button class="btn btn-primary btn-sm" data-action="confirm-assets">按建议生成资产 ${icon("arrow", 12)}</button><button class="btn btn-secondary btn-sm" data-action="review-low">先看低置信字段</button></div>`,
    { tools: ["preview_source", "suggest_field_mapping"], delay: 620 }
  );
}

async function confirmAssets() {
  state.stage = "assets";
  state.assetsCreated = true;
  renderChips();
  await tool(
    "confirm_assets",
    "write",
    "11 张资产 · 1,842 字段 · 0 条原始样例",
    { project_id: PROJECT.id, assets: 11, fields: 1842, persist_samples: false },
    { status: "ready", assets: 11, fields: 1842 },
    236
  );
  renderCanvas();
  await say(
    `<p>资产已生成：<strong>11 张表、1,842 个字段</strong>，其中 216 个敏感字段已标记。原始样例没有落盘。</p>
     <p>现在可以运行 32 条规则扫描，生成问题清单和 3 页体检报告。</p>
     <div class="msg-actions"><button class="btn btn-primary btn-sm" data-action="scan">开始扫描 ${icon("arrow", 12)}</button><button class="btn btn-secondary btn-sm" data-action="summary">生成接入小结</button></div>`,
    { tools: ["confirm_assets"], delay: 640 }
  );
}

async function clarify(text) {
  state.stage = "intent";
  renderChips();
  await say(
    `<p>我还没有拿到足够的接入信息。可以按这个格式说：</p>
     <p><strong>医院 + 级别 + 系统 + 数据在哪</strong>。例如：“平阴县人民医院，二甲，HIS/EMR/LIS 有脱敏 CSV，病案和医保走 SFTP”。</p>`,
    { delay: 420 }
  );
}

async function handleUser(text) {
  if (state.busy) return;
  const value = text.trim();
  if (!value) return;
  addUser(value);
  state.busy = true;
  $("#chatInput").value = "";
  resizeInput();
  try {
    if (state.stage === "idle") {
      await runIntent(value);
    } else if (/PACS/i.test(value)) {
      await say(
        `<p>PACS 会让范围变成 <strong>6 个系统</strong>，超出标准 5 个。建议放到第二阶段，先用手上的 5 个系统把第一份报告交付出来。</p>
         <p>当前范围保持不变，你可以继续创建项目。</p>`,
        { tools: ["scope_guard"], delay: 480 }
      );
    } else if (state.stage === "intent" && /确认|创建|可以|好/.test(value)) {
      await confirmCreate();
    } else if (state.stage === "project" && /数据源|登记|接入/.test(value)) {
      await registerSources();
    } else if (state.stage === "sources" && /预览|字段|看看/.test(value)) {
      await previewSources();
    } else if (state.stage === "preview" && /确认|生成|资产|可以/.test(value)) {
      await confirmAssets();
    } else if (state.stage === "assets" && /扫描/.test(value)) {
      showToast("扫描能力在 #4 接入；这里先演示对话驱动工具的模式");
    } else if (/确认|生成|可以/.test(value)) {
      await say(`<p>当前没有待确认的写入。你可以先看右侧轨迹，或点下方的下一步按钮。</p>`, {
        delay: 360,
      });
    } else {
      await say(
        `<p>收到。这个原型目前演示一条固定接入路径：创建项目 → 登记 CSV/SFTP → 预览字段 → 生成资产。</p>
         <p>你可以点下方的下一步，或输入“确认”继续。</p>`,
        { delay: 420 }
      );
    }
  } finally {
    state.busy = false;
    renderChips();
    $("#chatInput").focus();
  }
}

/* ---------------- 事件 ---------------- */

function resizeInput() {
  const input = $("#chatInput");
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 104)}px`;
}

document.addEventListener("click", (event) => {
  const target = event.target.closest("[data-action]");
  if (!target || state.busy) return;
  const action = target.dataset.action;
  if (action === "replay") {
    location.reload();
  } else if (action === "quick") {
    handleUser(target.dataset.text);
  } else if (action === "create-project") {
    state.busy = true;
    addUser("确认并创建");
    openGate().finally(() => {
      state.busy = false;
    });
  } else if (action === "confirm-create") {
    state.busy = true;
    addUser("确认创建");
    confirmCreate().finally(() => {
      state.busy = false;
    });
  } else if (action === "adjust") {
    handleUser("先调整");
  } else if (action === "register-sources") {
    state.busy = true;
    addUser("登记数据源");
    registerSources().finally(() => {
      state.busy = false;
    });
  } else if (action === "preview-sources") {
    state.busy = true;
    addUser("预览字段");
    previewSources().finally(() => {
      state.busy = false;
    });
  } else if (action === "confirm-assets") {
    state.busy = true;
    addUser("按建议生成资产");
    confirmAssets().finally(() => {
      state.busy = false;
    });
  } else if (action === "review-low") {
    showToast("低置信字段会单独列出，确认后才写入资产");
  } else if (action === "scan") {
    showToast("扫描能力在 #4 接入；当前原型到资产生成为止");
  } else if (action === "summary") {
    showToast("接入小结会包含项目、数据源、资产、审计和下一步");
  }
});

$("#chatForm").addEventListener("submit", (event) => {
  event.preventDefault();
  handleUser($("#chatInput").value);
});

$("#chatInput").addEventListener("input", resizeInput);
$("#chatInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("#chatForm").requestSubmit();
  }
});

async function init() {
  renderChips();
  renderCanvas();
  await sleep(350);
  addAssistant(
    `<p>我是接入助手。告诉我<strong>医院、要接的系统和数据在哪</strong>，我会先把意图拆成项目与范围，再逐步登记数据源。</p>
     <p>所有写入都会先给你确认；右侧能看到每一次工具调用。</p>`
  );
}

init();
