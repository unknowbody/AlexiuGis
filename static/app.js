const state = {
  user: null,
  roles: [],
  departments: [],
  layers: [],
  specializedTables: {},
  units: [],
  editingUnit: null,
  editingUser: null,
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    credentials: "same-origin",
    ...options,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "请求失败");
  return data;
}

function formatTime(ts) {
  if (!ts) return "";
  return new Date(ts * 1000).toLocaleString("zh-CN", { hour12: false });
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function showApp() {
  $("#loginView").classList.add("hidden");
  $("#appView").classList.remove("hidden");
}

function showLogin() {
  $("#appView").classList.add("hidden");
  $("#loginView").classList.remove("hidden");
}

function isMobileDevice() {
  return /Android|iPhone|iPad|iPod|Mobile|Windows Phone/i.test(navigator.userAgent) || window.matchMedia("(max-width: 768px)").matches;
}

async function bootstrap() {
  const data = await api("/api/bootstrap");
  Object.assign(state, data);
  $("#currentUser").textContent = `${state.user.display_name} / ${state.user.role}`;
  fillSelects();
  showApp();
  await Promise.all([loadSummary(), loadUnits(), loadUsers(), loadIssues(), loadAudit()]);
}

function fillSelects() {
  const layerOptions = ['<option value="">全部图层</option>']
    .concat(state.layers.map((layer) => `<option value="${layer.id}">${layer.name}</option>`))
    .join("");
  $("#layerFilter").innerHTML = layerOptions;
  $("select[name='layer_id']").innerHTML = state.layers.map((layer) => `<option value="${layer.id}">${layer.name}</option>`).join("");

  const departmentOptions = ['<option value="">未指定责任单位</option>']
    .concat(state.departments.map((dept) => `<option value="${dept.id}">${dept.name}</option>`))
    .join("");
  $("select[name='responsible_department_id']").innerHTML = departmentOptions;
  $("select[name='department_id']").innerHTML = departmentOptions;
  $("select[name='role_id']").innerHTML = state.roles.map((role) => `<option value="${role.id}">${role.name}</option>`).join("");
}

async function loadSummary() {
  const data = await api("/api/summary");
  $("#totalUnits").textContent = data.totals.total_units || 0;
  $("#locatedUnits").textContent = data.totals.located_units || 0;
  $("#missingCoordinates").textContent = data.totals.missing_coordinates || 0;
  $("#pendingAudit").textContent = data.totals.pending_audit || 0;
  $("#layerStats").innerHTML = data.by_layer
    .map((row) => `
      <div class="layer-row">
        <span class="layer-name"><i class="swatch" style="background:${row.style_color}"></i>${row.name}</span>
        <strong>${row.total}</strong>
      </div>
    `)
    .join("");
}

async function loadUnits() {
  const params = new URLSearchParams();
  if ($("#keywordFilter").value) params.set("keyword", $("#keywordFilter").value);
  if ($("#layerFilter").value) params.set("layer", $("#layerFilter").value);
  if ($("#coordinateFilter").value) params.set("coordinate_status", $("#coordinateFilter").value);
  const data = await api(`/api/units?${params.toString()}`);
  state.units = data.units;
  renderUnits();
  renderMap();
}

function renderUnits() {
  $("#unitsTable").innerHTML = state.units
    .map((unit) => {
      const coord = unit.longitude && unit.latitude ? `${unit.longitude.toFixed(6)}, ${unit.latitude.toFixed(6)}` : unit.coordinate_status;
      return `
        <tr>
          <td><strong>${unit.name}</strong><br><small>${unit.unit_type}</small></td>
          <td><span class="layer-name"><i class="swatch" style="background:${unit.style_color}"></i>${unit.layer_name}</span></td>
          <td>${unit.address || "-"}</td>
          <td>${coord}</td>
          <td>${unit.responsible_department || "-"}</td>
          <td>${unit.contact_name || "-"}<br><small>${unit.contact_phone || ""}</small></td>
          <td>${unit.status}<br><small>${unit.audit_status}</small></td>
          <td><button class="table-action" data-edit="${unit.id}">编辑</button></td>
        </tr>
      `;
    })
    .join("");
}

function renderMap() {
  const located = state.units.filter((unit) => unit.longitude && unit.latitude);
  const map = $("#mapCanvas");
  if (located.length === 0) {
    map.innerHTML = "";
    return;
  }
  const lngs = located.map((unit) => unit.longitude);
  const lats = located.map((unit) => unit.latitude);
  const minLng = Math.min(...lngs);
  const maxLng = Math.max(...lngs);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  map.innerHTML = located
    .map((unit) => {
      const x = maxLng === minLng ? 50 : 10 + ((unit.longitude - minLng) / (maxLng - minLng)) * 80;
      const y = maxLat === minLat ? 50 : 90 - ((unit.latitude - minLat) / (maxLat - minLat)) * 80;
      return `<button class="map-point" style="left:${x}%;top:${y}%;background:${unit.style_color}" title="${unit.name}"><span>${unit.name}</span></button>`;
    })
    .join("");
}

async function loadUsers() {
  if (state.user?.role !== "系统管理员") {
    $("#usersList").innerHTML = "<p>当前账号无用户管理权限。</p>";
    return;
  }
  const data = await api("/api/users");
  state.users = data.users;
  $("#usersList").innerHTML = data.users
    .map((user) => `
      <div class="user-row">
        <div><strong>${user.display_name}</strong><br><small>${user.username} / ${user.department || "未分配部门"}</small></div>
        <span>${user.role}</span><button class="table-action" data-edit-user="${user.id}">编辑</button>
      </div>
    `)
    .join("");
}


async function loadIssues() {
  const data = await api("/api/import-issues");
  const statusClass = (status) => status === "已导入" ? "ok" : "bad";
  $("#sourceTableList").innerHTML = data.sources
    .map((source) => `
      <div class="user-row issue-source ${statusClass(source.status)}">
        <div><strong>${source.name}</strong><br><small>${source.layer_name} / ${source.file_path || "未找到文件"}</small></div>
        <span>${source.status}<br><small>${source.imported_rows} 行 / ${source.issue_count} 问题</small></span>
      </div>
    `)
    .join("");
  $("#issueList").innerHTML = data.issues.length
    ? data.issues.map((issue) => `
      <div class="audit-row">
        <div><strong>${issue.source_table}</strong> ${issue.issue_type}<br><small>${issue.message}</small></div>
        <span>${issue.issue_level}<br><small>${issue.row_number ? `第 ${issue.row_number} 行` : "整表"}</small></span>
      </div>
    `).join("")
    : '<p>暂未发现未解决的数据问题。</p>';
}
async function loadAudit() {
  const data = await api("/api/audit");
  $("#auditList").innerHTML = data.logs
    .map((log) => `
      <div class="audit-row">
        <div><strong>${log.action}</strong> ${log.target_type}#${log.target_id || "-"}<br><small>${log.detail || ""}</small></div>
        <span>${log.user_name || "系统"}<br><small>${formatTime(log.created_at)}</small></span>
      </div>
    `)
    .join("");
}



function currentLayerName(form) {
  const layerId = Number(form.elements.layer_id.value);
  const layer = state.layers.find((item) => item.id === layerId);
  return layer?.name || "";
}

function renderSpecializedFields(form, values = {}) {
  const container = $("#specializedFields");
  if (!container) return;
  const layerName = currentLayerName(form);
  const schema = state.specializedTables?.[layerName];
  if (!schema) {
    container.innerHTML = "";
    return;
  }
  container.innerHTML = `
    <div class="specialized-title">
      <strong>${schema.label}专项字段</strong>
      <small>保存后写入 ${schema.table}</small>
    </div>
    <div class="specialized-grid">
      ${schema.fields
        .map((field) => {
          const inputType = field.type === "REAL" || field.type === "INTEGER" ? "number" : "text";
          const step = field.type === "REAL" ? ' step="0.000001"' : "";
          const value = values[field.name] ?? "";
          return `<label><span>${field.label}</span><input data-specialized="${field.name}" type="${inputType}"${step} value="${String(value).replaceAll('"', '&quot;')}" /></label>`;
        })
        .join("")}
    </div>
  `;
}

function collectSpecializedFields() {
  const values = {};
  $$('[data-specialized]').forEach((input) => {
    values[input.dataset.specialized] = input.value;
  });
  return values;
}

function switchView(viewName) {
  $$(".view").forEach((view) => view.classList.add("hidden"));
  $(`#${viewName}View`).classList.remove("hidden");
  $$(".nav-item").forEach((button) => button.classList.toggle("active", button.dataset.view === viewName));
  if (viewName !== "units") $$(".nav-subitem").forEach((button) => button.classList.remove("active"));
  const titles = { dashboard: "态势总览", units: "点位维护", users: "用户管理", issues: "数据问题", audit: "操作日志" };
  $("#viewTitle").textContent = titles[viewName];
  $("#newUnitBtn").classList.toggle("hidden", viewName !== "units" && viewName !== "dashboard");
}

function togglePointMaintenanceMenu(forceOpen) {
  const parent = $(".nav-parent");
  const submenu = $(".nav-submenu");
  const open = forceOpen ?? !submenu.classList.contains("open");
  submenu.classList.toggle("open", open);
  parent.setAttribute("aria-expanded", String(open));
}

async function selectPointLayer(button) {
  const layer = state.layers.find((item) => item.name === button.dataset.layerName);
  if (!layer) return;
  $("#layerFilter").value = String(layer.id);
  $$(".nav-subitem").forEach((item) => item.classList.toggle("active", item === button));
  switchView("units");
  togglePointMaintenanceMenu(true);
  await loadUnits();
}

function openUnitDialog(unit = null) {
  state.editingUnit = unit;
  const form = $("#unitForm");
  form.reset();
  $("#unitFormError").textContent = "";
  $("#unitDialogTitle").textContent = unit ? "编辑点位" : "新增点位";
  $("#archiveUnitBtn").classList.toggle("hidden", !unit);
  if (unit) {
    for (const [key, value] of Object.entries(unit)) {
      if (form.elements[key]) form.elements[key].value = value ?? "";
    }
    form.elements.attributes.value = JSON.stringify(unit.attributes || {}, null, 2);
    renderSpecializedFields(form, unit.specialized || {});
  } else {
    form.elements.audit_status.value = "待审核";
    form.elements.coordinate_status.value = "待补充";
    renderSpecializedFields(form, {});
  }
  $("#unitDialog").showModal();
}

async function saveUnit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formData(form);
  try {
    data.attributes = data.attributes ? JSON.parse(data.attributes) : {};
  } catch {
    $("#unitFormError").textContent = "扩展属性必须是合法 JSON";
    return;
  }
  data.specialized = collectSpecializedFields();
  const id = data.id;
  delete data.id;
  try {
    if (id) {
      await api(`/api/units/${id}`, { method: "PUT", body: JSON.stringify(data) });
    } else {
      await api("/api/units", { method: "POST", body: JSON.stringify(data) });
    }
    $("#unitDialog").close();
    await Promise.all([loadSummary(), loadUnits(), loadAudit()]);
  } catch (error) {
    $("#unitFormError").textContent = error.message;
  }
}

async function archiveUnit() {
  if (!state.editingUnit) return;
  await api(`/api/units/${state.editingUnit.id}`, { method: "DELETE" });
  $("#unitDialog").close();
  await Promise.all([loadSummary(), loadUnits(), loadAudit()]);
}

async function createUser(event) {
  event.preventDefault();
  $("#userFormError").textContent = "";
  try {
    const data = formData(event.currentTarget);
    const path = state.editingUser ? `/api/users/${state.editingUser.id}` : "/api/users";
    await api(path, { method: state.editingUser ? "PUT" : "POST", body: JSON.stringify(data) });
    resetUserForm();
    fillSelects();
    await Promise.all([loadUsers(), loadAudit()]);
  } catch (error) {
    $("#userFormError").textContent = error.message;
  }
}

function resetUserForm() {
  state.editingUser = null;
  const form = $("#userForm");
  form.reset();
  form.elements.password.required = true;
  form.elements.password.placeholder = "初始密码";
  $("#userFormTitle").textContent = "新增用户";
  $("#userSubmitBtn").textContent = "创建用户";
  $("#cancelUserEditBtn").classList.add("hidden");
}

function editUser(user) {
  state.editingUser = user;
  const form = $("#userForm");
  for (const [key, value] of Object.entries(user)) if (form.elements[key]) form.elements[key].value = value ?? "";
  form.elements.password.value = "";
  form.elements.password.required = false;
  form.elements.password.placeholder = "留空则不修改密码";
  $("#userFormTitle").textContent = "编辑用户";
  $("#userSubmitBtn").textContent = "保存修改";
  $("#cancelUserEditBtn").classList.remove("hidden");
}

$("#loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("#loginError").textContent = "";
  try {
    await api("/api/login", { method: "POST", body: JSON.stringify(formData(event.currentTarget)) });
    window.location.replace(isMobileDevice() ? "/mobile" : "/");
  } catch (error) {
    $("#loginError").textContent = error.message;
  }
});

$("#logoutBtn").addEventListener("click", async () => {
  await api("/api/logout", { method: "POST", body: "{}" });
  showLogin();
});

$$(".nav-item").forEach((button) => button.addEventListener("click", () => {
  if (button.classList.contains("nav-parent")) togglePointMaintenanceMenu();
  switchView(button.dataset.view);
}));
$$(".nav-subitem").forEach((button) => button.addEventListener("click", () => selectPointLayer(button)));
$("#newUnitBtn").addEventListener("click", () => openUnitDialog());
$("#closeUnitDialog").addEventListener("click", () => $("#unitDialog").close());
$("#unitForm").addEventListener("submit", saveUnit);
$("select[name='layer_id']").addEventListener("change", () => renderSpecializedFields($("#unitForm"), {}));
$("#archiveUnitBtn").addEventListener("click", archiveUnit);
$("#userForm").addEventListener("submit", createUser);
$("#cancelUserEditBtn").addEventListener("click", resetUserForm);
$("#usersList").addEventListener("click", (event) => {
  const button = event.target.closest("[data-edit-user]");
  if (!button) return;
  const user = state.users?.find((item) => item.id === Number(button.dataset.editUser));
  if (user) editUser(user);
});
$("#searchBtn").addEventListener("click", loadUnits);
$("#unitsTable").addEventListener("click", (event) => {
  const button = event.target.closest("[data-edit]");
  if (!button) return;
  const unit = state.units.find((item) => item.id === Number(button.dataset.edit));
  openUnitDialog(unit);
});

bootstrap().catch(() => showLogin());



