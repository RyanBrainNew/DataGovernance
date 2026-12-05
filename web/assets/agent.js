const state = {
  actor: localStorage.getItem("checkup.actor") || "交付负责人",
  projects: [],
  projectId: "",
  sessionId: "",
  examples: {},
  confirmation: null,
  busy: false,
};

const $ = (selector, root = document) => root.querySelector(selector);

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function showToast(message, isError = false) {
  const root = $("#toastRoot");
  root.innerHTML = `<div class="toast" style="${isError ? "border-color:#e4b6b1;color:#7c251e" : ""}">${esc(message)}</div>`;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => { root.innerHTML = ""; }, 3600);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-Actor": encodeURIComponent(state.actor),
      ...(options.headers || {}),
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error?.message || `请求失败（${response.status}）`);
  }
  return data;
}

function appendMessage(text, role = "assistant") {
  const item = document.createElement("article");
  item.className = `ag-msg${role === "user" ? " is-user" : ""}`;
  const avatar = role === "user" ? state.actor.slice(0, 1) : "澄";
  const name = role === "user" ? "你" : "接入助手";
  item.innerHTML = `
    <div class="ag-avatar">${esc(avatar)}</div>
    <div class="ag-bubble">
      <span class="ag-msg-name">${esc(name)}</span>
      <p>${esc(text)}</p>
    </div>`;
  $("#chatMessages").append(item);
  $("#chatMessages").scrollTop = $("#chatMessages").scrollHeight;
  return item;
}

function appendTyping() {
  const item = document.createElement("article");
  item.className = "ag-msg";
  item.innerHTML = `
    <div class="ag-avatar">澄</div>
    <div class="ag-bubble"><span class="ag-typing"><i></i><i></i><i></i></span></div>`;
  $("#chatMessages").append(item);
  $("#chatMessages").scrollTop = $("#chatMessages").scrollHeight;
  return item;
}

function renderChips() {
  const chips = [];
  if (state.examples.csv_directory) {
    chips.push({ label: "示例：接入 HIS CSV 目录", text: `接入 HIS 的 CSV 目录 ${state.examples.csv_directory}` });
    chips.push({ label: "示例：接入五系统 HIS", text: `接入五系统仿真包的 HIS 目录 ${state.examples.five_system_his}` });
  }
  chips.push({ label: "示例：SFTP 病案首页", text: "我要接 SFTP 的病案首页" });
  $("#quickChips").innerHTML = chips
    .map((chip) => `<button type="button" class="ag-chip" data-text="${esc(chip.text)}">${esc(chip.label)}</button>`)
    .join("");
}

function setBusy(value) {
  state.busy = value;
  $("#chatForm button").disabled = value;
  $("#manualForm button").disabled = value;
  for (const button of document.querySelectorAll("[data-commit]")) {
    button.disabled = value;
  }
}

function renderTrace(items = []) {
  const list = $("#traceList");
  $("#traceCount").textContent = `${items.length} 次`;
  if (!items.length) {
    list.innerHTML = `<div class="ag-empty ag-empty-sm"><p>还没有工具调用。</p></div>`;
    return;
  }
  list.innerHTML = items.map((item) => `
    <article class="ag-trace-item">
      <div class="ag-trace-top">
        <span class="ag-trace-name">${esc(item.tool_name)}</span>
        <span class="ag-kind ${item.kind === "write" ? "is-write" : "is-read"}">${item.kind === "write" ? "写入" : "读取"}</span>
        <span class="ag-latency">${esc(item.latency_ms)}ms</span>
      </div>
      <p>${esc(item.kind === "write" ? "服务端写入或生成确认单" : "服务端读取与预览")} · ${esc(item.actor)}</p>
      <details>
        <summary>参数与结果</summary>
        <pre>${esc(JSON.stringify({ args: item.args, result: item.result }, null, 2))}</pre>
      </details>
    </article>`).join("");
  list.scrollTop = list.scrollHeight;
}

function sourceArtifact(source, stage) {
  const status = stage === "committed" ? "已连接" : stage === "preview_ready" ? "已预览" : "草稿";
  const badge = stage === "committed" ? "badge-green" : stage === "preview_ready" ? "badge-blue" : "badge-amber";
  return `
    <article class="ag-artifact">
      <div class="ag-artifact-head">
        <div>
          <p class="ag-artifact-kicker">SOURCE OBJECT</p>
          <h3>${esc(source.name || "待登记数据源")}</h3>
          <p class="ag-artifact-sub">${esc(source.system || "未映射系统")} · ${esc(source.source_type_label || source.source_type || "目录")} · ${esc(source.path || "等待路径")}</p>
        </div>
        <span class="badge ${badge}">${status}</span>
      </div>
      <div class="ag-artifact-body">
        <div class="ag-stats">
          <div class="ag-stat"><span>系统</span><strong>${esc(source.system || "—")}</strong></div>
          <div class="ag-stat"><span>方式</span><strong style="font-size:11px">${esc(source.source_type || "directory")}</strong></div>
          <div class="ag-stat"><span>资产</span><strong>${esc(source.asset_count ?? "—")}</strong></div>
          <div class="ag-stat"><span>状态</span><strong style="font-size:11px">${esc(source.status || "draft")}</strong></div>
        </div>
        ${source.last_error ? `<p class="ag-notice">${esc(source.last_error)}</p>` : ""}
      </div>
    </article>`;
}

function previewArtifact(data) {
  const items = data.preview?.items || [];
  const confirmation = data.confirmation;
  return `
    <article class="ag-artifact">
      <div class="ag-artifact-head">
        <div>
          <p class="ag-artifact-kicker">SERVER PREVIEW</p>
          <h3>${items.length} 个资产 · ${items.reduce((sum, item) => sum + item.field_count, 0)} 个字段</h3>
          <p class="ag-artifact-sub">预览只读 · 敏感值已掩码 · 尚未创建 Asset</p>
        </div>
        <span class="badge badge-blue">只读预览</span>
      </div>
      <div class="ag-artifact-body">
        ${confirmation ? `<p class="ag-notice">${esc(confirmation.summary?.notice || "确认后才写入资产")} 确认单 ${esc(confirmation.id)}，${esc(confirmation.expires_at)} 过期。</p>` : ""}
        ${confirmation && confirmation.status === "pending" ? `
          <div class="ag-confirm">
            <p>人工确认门禁<code>${esc(confirmation.id)}</code></p>
            <button class="btn btn-primary btn-sm" type="button" data-commit="${esc(confirmation.id)}">确认写入资产</button>
          </div>` : ""}
        <div class="ag-item-list">
          ${items.map((item) => `
            <div class="ag-item">
              <div class="ag-item-head">
                <div><strong>${esc(item.technical_name)}</strong><span>${esc(item.relative_path)}${item.sheet_name ? ` / ${esc(item.sheet_name)}` : ""}</span></div>
                <span class="badge badge-quiet">${esc(item.row_count)} 行</span>
              </div>
              <div class="ag-item-head" style="margin-top:4px">
                <span>${esc(item.encoding)} · ${esc(item.delimiter || "excel")} · ${esc(item.field_count)} 字段</span>
                <span>${esc(item.asset_suggestion?.business_name || "")}</span>
              </div>
              <div class="ag-fields">
                ${(item.fields || []).map((field) => `<span class="ag-field ${field.sensitivity_level === "high" ? "is-high" : ""}">${esc(field.name)}<small> ${esc(field.data_type)}</small></span>`).join("")}
              </div>
            </div>`).join("")}
        </div>
      </div>
    </article>`;
}

function committedArtifact(data) {
  return `
    <article class="ag-artifact">
      <div class="ag-artifact-head">
        <div>
          <p class="ag-artifact-kicker">COMMITTED ASSETS</p>
          <h3>${data.assets?.length || 0} 个资产已落库</h3>
          <p class="ag-artifact-sub">确认单 ${esc(data.confirmation?.id || "")} · 已使用</p>
        </div>
        <span class="badge badge-green">已写入</span>
      </div>
      <div class="ag-artifact-body">
        <p class="ag-notice is-ok">${esc(data.confirmation?.summary?.notice || "资产已写入项目。")}</p>
        <div class="ag-item-list">
          ${(data.assets || []).map((asset) => `
            <div class="ag-item">
              <div class="ag-item-head">
                <div><strong>${esc(asset.business_name)}</strong><span>${esc(asset.technical_name)} · ${esc(asset.relative_path)}</span></div>
                <span class="badge badge-quiet">${esc(asset.row_count)} 行</span>
              </div>
            </div>`).join("")}
        </div>
        <div class="ag-confirm">
          <p>下一步<code>回到项目工作区，启动规则扫描</code></p>
          <a class="btn btn-secondary btn-sm" href="/">打开项目</a>
        </div>
      </div>
    </article>`;
}

function renderCanvas(data) {
  const stage = data.stage || "collecting";
  const labels = {
    collecting: "等待路径",
    sftp_collecting: "等待 SFTP",
    sftp_ready: "SFTP 配置就绪",
    preview_ready: "待人工确认",
    committed: "已写入",
  };
  const badge = $("#canvasStage");
  badge.textContent = labels[stage] || stage;
  badge.className = `badge ${stage === "committed" ? "badge-green" : stage === "preview_ready" ? "badge-amber" : "badge-quiet"}`;

  let html = "";
  if (data.source) html += sourceArtifact(data.source, stage);
  if (stage === "preview_ready") html += previewArtifact(data);
  if (stage === "committed") html += committedArtifact(data);
  if (!html) {
    html = `<div class="ag-empty"><div class="ag-empty-mark">+</div><h3>等待接入对象</h3><p>助手会先登记 Source，再展示服务端预览。画布不展示模型生成的内容。</p></div>`;
  }
  $("#canvasBody").innerHTML = html;
}

async function startSession() {
  if (!state.projectId) return;
  setBusy(true);
  try {
    const data = await api("/api/agent/sessions", {
      method: "POST",
      body: JSON.stringify({ project_id: state.projectId }),
    });
    state.sessionId = data.session.id;
    state.confirmation = null;
    $("#chatMessages").innerHTML = "";
    appendMessage(data.reply);
    $("#projectMeta").textContent = `${data.project.hospital_name} · ${data.project.owner}`;
    renderCanvas({});
    renderTrace([]);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    setBusy(false);
  }
}

async function sendMessage(text) {
  if (!text.trim() || state.busy) return;
  if (!state.sessionId) await startSession();
  if (!state.sessionId) return;
  appendMessage(text, "user");
  $("#chatInput").value = "";
  const typing = appendTyping();
  setBusy(true);
  try {
    const data = await api(`/api/agent/sessions/${state.sessionId}/messages`, {
      method: "POST",
      body: JSON.stringify({ message: text }),
    });
    typing.remove();
    appendMessage(data.reply);
    if (data.trace?.length) renderTrace(data.trace);
    renderCanvas(data);
    if (data.confirmation) state.confirmation = data.confirmation;
  } catch (error) {
    typing.remove();
    appendMessage(`操作失败：${error.message}`);
    showToast(error.message, true);
  } finally {
    setBusy(false);
  }
}

async function commit(confirmationId) {
  if (!confirmationId || state.busy) return;
  setBusy(true);
  try {
    const data = await api(`/api/agent/confirmations/${confirmationId}/commit`, {
      method: "POST",
    });
    appendMessage(data.reply);
    renderCanvas(data);
    renderTrace(data.trace || []);
    showToast("资产已写入项目");
  } catch (error) {
    appendMessage(`确认失败：${error.message}`);
    showToast(error.message, true);
  } finally {
    setBusy(false);
  }
}

async function manualPrepare(event) {
  event.preventDefault();
  if (!state.projectId || state.busy) return;
  const form = new FormData(event.currentTarget);
  const sourceType = form.get("source_type");
  const source = {
    name: form.get("name"),
    system: form.get("system"),
    source_type: sourceType,
    path: form.get("path"),
    owner: state.actor,
  };
  if (sourceType === "sftp") {
    source.sftp_host = form.get("sftp_host");
    source.sftp_username = form.get("sftp_username");
    source.sftp_port = Number(form.get("sftp_port") || 22);
    source.credential_env = form.get("credential_env");
  }
  setBusy(true);
  try {
    const data = await api("/api/agent/prepare", {
      method: "POST",
      body: JSON.stringify({ project_id: state.projectId, source, limit: 20 }),
    });
    appendMessage("手工表单已生成服务端预览与确认单，请在画布中核对后确认写入。");
    renderCanvas(data);
    renderTrace(data.trace || []);
    if (data.confirmation) state.confirmation = data.confirmation;
  } catch (error) {
    appendMessage(`手工预览失败：${error.message}`);
    showToast(error.message, true);
  } finally {
    setBusy(false);
  }
}

function bindEvents() {
  $("#chatForm").addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage($("#chatInput").value);
  });
  $("#chatInput").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      $("#chatForm").requestSubmit();
    }
  });
  $("#quickChips").addEventListener("click", (event) => {
    const button = event.target.closest("[data-text]");
    if (button) sendMessage(button.dataset.text);
  });
  $("#canvasBody").addEventListener("click", (event) => {
    const button = event.target.closest("[data-commit]");
    if (button) commit(button.dataset.commit);
  });
  $("#manualForm").addEventListener("submit", manualPrepare);
  $("#manualType").addEventListener("change", (event) => {
    for (const label of document.querySelectorAll("[data-sftp]")) {
      label.hidden = event.target.value !== "sftp";
    }
  });
  $("#operator").addEventListener("change", async (event) => {
    state.actor = event.target.value.trim() || "交付负责人";
    localStorage.setItem("checkup.actor", state.actor);
    await startSession();
  });
  $("#projectSelect").addEventListener("change", async (event) => {
    state.projectId = event.target.value;
    state.sessionId = "";
    await startSession();
  });
}

async function init() {
  $("#operator").value = state.actor;
  bindEvents();
  try {
    [state.examples, state.projects] = await Promise.all([
      api("/api/agent/examples"),
      api("/api/projects?status=active&limit=100").then((data) => data.items),
    ]);
  } catch (error) {
    showToast(error.message, true);
    return;
  }
  renderChips();
  if (!state.projects.length) {
    $("#projectSelect").innerHTML = `<option>没有进行中的项目</option>`;
    $("#projectMeta").textContent = "请先在工作区启动项目";
    appendMessage("还没有进行中的体检项目。请先返回项目工作区创建并启动项目，再回来接入数据。");
    return;
  }
  $("#projectSelect").innerHTML = state.projects
    .map((project) => `<option value="${esc(project.id)}">${esc(project.hospital_name)} · ${esc(project.id)}</option>`)
    .join("");
  state.projectId = state.projects[0].id;
  await startSession();
}

document.addEventListener("DOMContentLoaded", init);
