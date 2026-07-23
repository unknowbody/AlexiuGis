<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { api } from './api';
import type {
  AuditLog,
  BootstrapPayload,
  Department,
  ImportSource,
  Layer,
  ManagedUser,
  Role,
  SpecializedTable,
  SummaryPayload,
  UnitRecord,
  UserProfile,
} from './types';

type ViewName = 'dashboard' | 'units' | 'users' | 'departments' | 'importIssues' | 'auditLogs' | 'migration';

interface UnitFormState {
  id?: number;
  name: string;
  unit_type: string;
  layer_id: string;
  address: string;
  longitude: string;
  latitude: string;
  coordinate_status: string;
  responsible_department_id: string;
  contact_name: string;
  contact_phone: string;
  status: string;
  audit_status: string;
  attributes: string;
  remark: string;
  source_name: string;
  specialized: Record<string, string>;
}

const loginForm = reactive({ username: 'User01', password: 'User01@2026' });
const userForm = reactive({
  id: 0,
  username: '',
  display_name: '',
  phone: '',
  department_id: '',
  role_id: '',
  password: '',
  confirm_password: '',
});
const departmentForm = reactive({
  id: 0,
  name: '',
  region: '净月',
  duty: '',
});

const unitForm = reactive<UnitFormState>(emptyUnitForm());
const state = reactive({
  user: null as UserProfile | null,
  roles: [] as Role[],
  departments: [] as Department[],
  layers: [] as Layer[],
  specializedTables: {} as Record<string, SpecializedTable>,
  summary: null as SummaryPayload | null,
  units: [] as UnitRecord[],
  users: [] as ManagedUser[],
  managedDepartments: [] as Department[],
  importSources: [] as ImportSource[],
  auditLogs: [] as AuditLog[],
});

const activeView = ref<ViewName>('dashboard');
const loading = ref(false);
const loginError = ref('');
const pageError = ref('');
const unitDialogOpen = ref(false);
const userDialogOpen = ref(false);
const departmentDialogOpen = ref(false);
const keyword = ref('');
const layerFilter = ref('');
const coordinateFilter = ref('');

const isAdmin = computed(() => state.user?.role === '系统管理员');
const accessibleDepartments = computed(() => {
  if (isAdmin.value) return state.departments;
  return state.departments.filter((dept) => dept.region && dept.region === state.user?.department_region);
});
const activeLayer = computed(() => state.layers.find((layer) => String(layer.id) === unitForm.layer_id));
const activeSpecializedTable = computed(() => {
  const layerName = activeLayer.value?.name || '';
  return state.specializedTables[layerName];
});

const navItems: Array<{ key: ViewName; label: string; badge?: string }> = [
  { key: 'dashboard', label: '工作台' },
  { key: 'users', label: '用户权限' },
  { key: 'departments', label: '部门维护' },
];

function emptyUnitForm(): UnitFormState {
  return {
    name: '',
    unit_type: '',
    layer_id: '',
    address: '',
    longitude: '',
    latitude: '',
    coordinate_status: '待补充',
    responsible_department_id: '',
    contact_name: '',
    contact_phone: '',
    status: '待核定',
    audit_status: '待审核',
    attributes: '{}',
    remark: '',
    source_name: '',
    specialized: {},
  };
}

function formatTime(value: number) {
  if (!value) return '-';
  return new Date(value * 1000).toLocaleString('zh-CN', { hour12: false });
}

function departmentLabel(dept?: Pick<Department, 'name' | 'region'> | null) {
  if (!dept) return '未分配部门';
  return dept.region ? `${dept.region} / ${dept.name}` : dept.name;
}

function userDepartmentLabel(user?: Pick<UserProfile, 'department' | 'department_region'> | null) {
  if (!user?.department) return '未分配部门';
  return user.department_region ? `${user.department_region} / ${user.department}` : user.department;
}

function resetUnitForm(unit?: UnitRecord) {
  Object.assign(unitForm, emptyUnitForm());
  if (!unit) {
    unitForm.layer_id = state.layers[0] ? String(state.layers[0].id) : '';
    unitForm.responsible_department_id = accessibleDepartments.value[0] ? String(accessibleDepartments.value[0].id) : '';
    return;
  }
  unitForm.id = unit.id;
  unitForm.name = unit.name || '';
  unitForm.unit_type = unit.unit_type || '';
  unitForm.layer_id = String(unit.layer_id || '');
  unitForm.address = unit.address || '';
  unitForm.longitude = unit.longitude == null ? '' : String(unit.longitude);
  unitForm.latitude = unit.latitude == null ? '' : String(unit.latitude);
  unitForm.coordinate_status = unit.coordinate_status || '待补充';
  unitForm.responsible_department_id = unit.responsible_department_id == null ? '' : String(unit.responsible_department_id);
  unitForm.contact_name = unit.contact_name || '';
  unitForm.contact_phone = unit.contact_phone || '';
  unitForm.status = unit.status || '待核定';
  unitForm.audit_status = unit.audit_status || '待审核';
  unitForm.attributes = JSON.stringify(unit.attributes || {}, null, 2);
  unitForm.remark = unit.remark || '';
  unitForm.source_name = unit.source_name || '';
  unitForm.specialized = Object.fromEntries(
    Object.entries(unit.specialized || {}).map(([key, value]) => [key, value == null ? '' : String(value)]),
  );
}

async function bootstrap() {
  loading.value = true;
  pageError.value = '';
  try {
    const data = await api<BootstrapPayload>('/api/bootstrap');
    state.user = data.user;
    state.roles = data.roles;
    state.departments = data.departments;
    state.layers = data.layers;
    state.specializedTables = data.specializedTables;
    await loadViewData();
  } catch (error) {
    state.user = null;
  } finally {
    loading.value = false;
  }
}

async function login() {
  loginError.value = '';
  loading.value = true;
  try {
    await api('/api/login', {
      body: JSON.stringify(loginForm),
      method: 'POST',
    });
    await bootstrap();
  } catch (error) {
    loginError.value = error instanceof Error ? error.message : '登录失败';
  } finally {
    loading.value = false;
  }
}

async function logout() {
  await api('/api/logout', { body: '{}', method: 'POST' });
  state.user = null;
}

async function loadViewData() {
  if (!state.user) return;
  const view = activeView.value;
  if (view === 'dashboard') await loadDashboard();
  if (view === 'units') await loadUnits();
  if (view === 'users') await loadUsers();
  if (view === 'departments') await loadDepartments();
  if (view === 'importIssues') await loadIssues();
  if (view === 'auditLogs') await loadAudit();
}

async function switchView(view: ViewName) {
  activeView.value = view;
  pageError.value = '';
  loading.value = true;
  try {
    await loadViewData();
  } catch (error) {
    pageError.value = error instanceof Error ? error.message : '加载失败';
  } finally {
    loading.value = false;
  }
}

async function switchUnitLayer(layerId = '') {
  layerFilter.value = layerId;
  await switchView('units');
}

function pageTitle() {
  if (activeView.value === 'units') return '点位中心';
  if (activeView.value === 'importIssues') return '导入治理';
  if (activeView.value === 'auditLogs') return '审计日志';
  if (activeView.value === 'migration') return '迁移计划';
  return navItems.find((item) => item.key === activeView.value)?.label || '';
}

async function loadDashboard() {
  state.summary = await api<SummaryPayload>('/api/summary');
}

async function loadUnits() {
  const params = new URLSearchParams();
  if (keyword.value) params.set('keyword', keyword.value);
  if (layerFilter.value) params.set('layer', layerFilter.value);
  if (coordinateFilter.value) params.set('coordinate_status', coordinateFilter.value);
  const data = await api<{ units: UnitRecord[] }>(`/api/units?${params.toString()}`);
  state.units = data.units;
}

async function loadUsers() {
  if (!isAdmin.value) return;
  const data = await api<{ users: ManagedUser[] }>('/api/users');
  state.users = data.users;
}

async function loadDepartments() {
  if (!isAdmin.value) return;
  const data = await api<{ departments: Department[] }>('/api/departments');
  state.managedDepartments = data.departments;
  state.departments = data.departments;
}

async function loadIssues() {
  const data = await api<{ sources: ImportSource[] }>('/api/import-issues');
  state.importSources = data.sources;
}

async function loadAudit() {
  const data = await api<{ logs: AuditLog[] }>('/api/audit');
  state.auditLogs = data.logs;
}

function openUnitDialog(unit?: UnitRecord) {
  resetUnitForm(unit);
  unitDialogOpen.value = true;
}

function onLayerChange() {
  unitForm.specialized = {};
}

async function saveUnit() {
  let attributes: Record<string, unknown>;
  try {
    attributes = unitForm.attributes ? JSON.parse(unitForm.attributes) : {};
  } catch {
    pageError.value = '扩展属性必须是合法 JSON';
    return;
  }
  const payload = {
    name: unitForm.name,
    unit_type: unitForm.unit_type,
    layer_id: unitForm.layer_id,
    address: unitForm.address,
    longitude: unitForm.longitude,
    latitude: unitForm.latitude,
    coordinate_status: unitForm.coordinate_status,
    responsible_department_id: unitForm.responsible_department_id,
    contact_name: unitForm.contact_name,
    contact_phone: unitForm.contact_phone,
    status: unitForm.status,
    audit_status: unitForm.audit_status,
    attributes,
    specialized: unitForm.specialized,
    remark: unitForm.remark,
    source_name: unitForm.source_name,
  };
  const path = unitForm.id ? `/api/units/${unitForm.id}` : '/api/units';
  await api(path, { body: JSON.stringify(payload), method: unitForm.id ? 'PUT' : 'POST' });
  unitDialogOpen.value = false;
  await Promise.all([loadUnits(), loadDashboard().catch(() => undefined), loadAudit().catch(() => undefined)]);
}

async function archiveUnit() {
  if (!unitForm.id) return;
  await api(`/api/units/${unitForm.id}`, { method: 'DELETE' });
  unitDialogOpen.value = false;
  await loadUnits();
}

function openUserDialog(user?: ManagedUser) {
  Object.assign(userForm, {
    id: user?.id || 0,
    username: user?.username || '',
    display_name: user?.display_name || '',
    phone: user?.phone || '',
    department_id: user?.department_id == null ? '' : String(user.department_id),
    role_id: user?.role_id == null ? String(state.roles[0]?.id || '') : String(user.role_id),
    password: '',
    confirm_password: '',
  });
  userDialogOpen.value = true;
}

async function saveUser() {
  if (userForm.password !== userForm.confirm_password) {
    pageError.value = '两次输入的密码不一致';
    return;
  }
  const { confirm_password, ...payload } = userForm;
  const path = userForm.id ? `/api/users/${userForm.id}` : '/api/users';
  await api(path, { body: JSON.stringify(payload), method: userForm.id ? 'PUT' : 'POST' });
  userDialogOpen.value = false;
  await Promise.all([loadUsers(), loadAudit().catch(() => undefined)]);
}

function openDepartmentDialog(department?: Department) {
  Object.assign(departmentForm, {
    id: department?.id || 0,
    name: department?.name || '',
    region: department?.region || '净月',
    duty: department?.duty || '',
  });
  departmentDialogOpen.value = true;
}

async function saveDepartment() {
  const payload = { ...departmentForm };
  const path = departmentForm.id ? `/api/departments/${departmentForm.id}` : '/api/departments';
  await api(path, { body: JSON.stringify(payload), method: departmentForm.id ? 'PUT' : 'POST' });
  departmentDialogOpen.value = false;
  await Promise.all([loadDepartments(), loadAudit().catch(() => undefined)]);
}

async function deleteDepartment() {
  if (!departmentForm.id) return;
  await api(`/api/departments/${departmentForm.id}`, { method: 'DELETE' });
  departmentDialogOpen.value = false;
  await Promise.all([loadDepartments(), loadAudit().catch(() => undefined)]);
}

onMounted(bootstrap);
</script>

<template>
  <main v-if="!state.user" class="login-page">
    <section class="login-panel">
      <p class="eyebrow">AlexiuGIS / Vue Admin</p>
      <h1>净月应急一图通达后台</h1>
      <p>Vue 重构版已接入现有 Python 后端，先承接核心维护流程。</p>
      <form class="login-form" @submit.prevent="login">
        <label>
          <span>用户名</span>
          <input v-model="loginForm.username" autocomplete="username" />
        </label>
        <label>
          <span>密码</span>
          <input v-model="loginForm.password" autocomplete="current-password" type="password" />
        </label>
        <button :disabled="loading" type="submit">{{ loading ? '登录中...' : '登录后台' }}</button>
        <strong v-if="loginError" class="form-error">{{ loginError }}</strong>
      </form>
    </section>
  </main>

  <main v-else class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <span>AG</span>
        <div>
          <strong>AlexiuAdmin</strong>
        </div>
      </div>
      <nav>
        <button
          :class="{ active: activeView === 'dashboard' }"
          type="button"
          @click="switchView('dashboard')"
        >
          工作台
        </button>
        <section class="nav-group">
          <button
            :class="{ active: activeView === 'units' && !layerFilter }"
            type="button"
            @click="switchUnitLayer()"
          >
            点位中心
          </button>
          <div class="nav-children">
            <button
              v-for="layer in state.layers"
              :key="layer.id"
              :class="{ active: activeView === 'units' && layerFilter === String(layer.id) }"
              type="button"
              @click="switchUnitLayer(String(layer.id))"
            >
              {{ layer.name }}
            </button>
          </div>
        </section>
        <button
          :class="{ active: activeView === 'users' }"
          type="button"
          @click="switchView('users')"
        >
          用户权限
        </button>
        <button
          v-if="isAdmin"
          :class="{ active: activeView === 'departments' }"
          type="button"
          @click="switchView('departments')"
        >
          部门维护
        </button>
        <section class="nav-group">
          <button
            :class="{ active: ['importIssues', 'auditLogs', 'migration'].includes(activeView) }"
            type="button"
            @click="switchView('importIssues')"
          >
            日志管理
          </button>
          <div class="nav-children">
            <button
              :class="{ active: activeView === 'importIssues' }"
              type="button"
              @click="switchView('importIssues')"
            >
              导入治理
            </button>
            <button
              :class="{ active: activeView === 'auditLogs' }"
              type="button"
              @click="switchView('auditLogs')"
            >
              审计日志
            </button>
            <button
              :class="{ active: activeView === 'migration' }"
              type="button"
              @click="switchView('migration')"
            >
              迁移计划
            </button>
          </div>
        </section>
      </nav>
      <div class="profile">
        <strong>{{ state.user.display_name }}</strong>
        <span>{{ state.user.role }} / {{ userDepartmentLabel(state.user) }}</span>
        <button type="button" @click="logout">退出</button>
      </div>
    </aside>

    <section class="workspace">
      <header class="topbar">
        <div>
          <p class="eyebrow">迁移 MVP</p>
          <h2>{{ pageTitle() }}</h2>
        </div>
        <button v-if="activeView === 'units'" class="primary" type="button" @click="openUnitDialog()">新增点位</button>
        <button v-if="activeView === 'users' && isAdmin" class="primary" type="button" @click="openUserDialog()">新增用户</button>
        <button v-if="activeView === 'departments' && isAdmin" class="primary" type="button" @click="openDepartmentDialog()">新增部门</button>
      </header>

      <p v-if="pageError" class="page-error">{{ pageError }}</p>

      <section v-if="activeView === 'dashboard'" class="view">
        <div class="metric-grid">
          <article class="metric">
            <span>点位总数</span>
            <strong>{{ state.summary?.totals.total_units || 0 }}</strong>
          </article>
          <article class="metric">
            <span>已定位</span>
            <strong>{{ state.summary?.totals.located_units || 0 }}</strong>
          </article>
          <article class="metric warning">
            <span>坐标待补充</span>
            <strong>{{ state.summary?.totals.missing_coordinates || 0 }}</strong>
          </article>
          <article class="metric">
            <span>待审核</span>
            <strong>{{ state.summary?.totals.pending_audit || 0 }}</strong>
          </article>
        </div>
        <div class="content-grid">
          <section class="panel">
            <h3>图层资源</h3>
            <div class="stat-list">
              <div v-for="row in state.summary?.by_layer || []" :key="row.name">
                <span><i :style="{ background: row.style_color }"></i>{{ row.name }}</span>
                <strong>{{ row.total }}</strong>
              </div>
            </div>
          </section>
          <section class="panel">
            <h3>迁移状态</h3>
            <div class="timeline">
              <span class="done">Vue 骨架</span>
              <span class="done">接入现有 API</span>
              <span>FastAPI 拆分</span>
              <span>权限/导入/审核</span>
              <span>PostgreSQL 部署</span>
            </div>
          </section>
        </div>
      </section>

      <section v-if="activeView === 'units'" class="view">
        <div class="filters">
          <input v-model="keyword" placeholder="搜索名称 / 地址 / 联系人" @keyup.enter="loadUnits" />
          <select v-model="coordinateFilter">
            <option value="">全部坐标状态</option>
            <option>已定位</option>
            <option>待补充</option>
            <option>待核定</option>
          </select>
          <button type="button" @click="loadUnits">查询</button>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>名称</th>
                <th>图层</th>
                <th>地址</th>
                <th>坐标</th>
                <th>责任单位</th>
                <th>状态</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="unit in state.units" :key="unit.id">
                <td><strong>{{ unit.name }}</strong><small>{{ unit.unit_type }}</small></td>
                <td><span class="layer-pill" :style="{ '--layer': unit.style_color }">{{ unit.layer_name }}</span></td>
                <td>{{ unit.address || '-' }}</td>
                <td>{{ unit.longitude && unit.latitude ? `${unit.longitude}, ${unit.latitude}` : unit.coordinate_status }}</td>
                <td>{{ unit.responsible_department || '-' }}</td>
                <td>{{ unit.status }}<small>{{ unit.audit_status }}</small></td>
                <td><button class="link-btn" type="button" @click="openUnitDialog(unit)">编辑</button></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-if="activeView === 'users'" class="view">
        <section v-if="!isAdmin" class="panel">当前账号无用户管理权限。</section>
        <div v-else class="card-list">
          <article v-for="user in state.users" :key="user.id" class="list-card">
            <div>
              <strong>{{ user.display_name }}</strong>
              <span>{{ user.username }} / {{ userDepartmentLabel(user) }}</span>
            </div>
            <span>{{ user.role }}</span>
            <button class="link-btn" type="button" @click="openUserDialog(user)">编辑</button>
          </article>
        </div>
      </section>

      <section v-if="activeView === 'departments'" class="view">
        <section v-if="!isAdmin" class="panel">当前账号无部门维护权限。</section>
        <div v-else class="card-list">
          <article v-for="department in state.managedDepartments" :key="department.id" class="list-card">
            <div>
              <strong>{{ departmentLabel(department) }}</strong>
              <span>{{ department.duty || '未填写职责' }}</span>
            </div>
            <span>{{ department.user_count || 0 }} 个用户 / {{ department.unit_count || 0 }} 个点位</span>
            <button class="link-btn" type="button" @click="openDepartmentDialog(department)">编辑</button>
          </article>
        </div>
      </section>

      <section v-if="activeView === 'importIssues'" class="view">
        <section class="panel">
          <h3>导入治理</h3>
          <div class="card-list">
          <article v-for="source in state.importSources" :key="source.name" class="list-card">
            <div>
              <strong>{{ source.name }}</strong>
              <span>{{ source.layer_name }} / {{ source.file_path || '未绑定源文件' }}</span>
            </div>
            <span>{{ source.status }}</span>
            <small>{{ source.imported_rows }} 行 / {{ source.issue_count }} 个问题</small>
          </article>
          </div>
        </section>
      </section>

      <section v-if="activeView === 'auditLogs'" class="view">
        <section class="panel">
          <h3>审计日志</h3>
          <div class="audit-list">
          <article v-for="log in state.auditLogs" :key="log.id">
            <div>
              <strong>{{ log.action }}</strong>
              <span>{{ log.target_type }}#{{ log.target_id || '-' }} {{ log.detail || '' }}</span>
            </div>
            <time>{{ log.user_name || '系统' }} / {{ formatTime(log.created_at) }}</time>
          </article>
          </div>
        </section>
      </section>

      <section v-if="activeView === 'migration'" class="view">
        <section class="panel migration">
          <h3>迁移路线</h3>
          <ol>
            <li><strong>Vue 前端重构：</strong>当前 MVP 已开始，先接现有 Python API。</li>
            <li><strong>FastAPI 后端迁移：</strong>拆出 auth、users、units、audit 等模块。</li>
            <li><strong>后台能力升级：</strong>补齐菜单权限、按钮权限、字典、导入批次、审核流。</li>
            <li><strong>数据库部署升级：</strong>从 SQLite 迁移到 PostgreSQL，完善备份。</li>
          </ol>
        </section>
      </section>
    </section>

    <div v-if="unitDialogOpen" class="modal-backdrop">
      <form class="modal large" @submit.prevent="saveUnit">
        <header>
          <h3>{{ unitForm.id ? '编辑点位' : '新增点位' }}</h3>
          <button type="button" @click="unitDialogOpen = false">关闭</button>
        </header>
        <div class="form-grid">
          <label><span>点位名称</span><input v-model="unitForm.name" required /></label>
          <label><span>点位类型</span><input v-model="unitForm.unit_type" required /></label>
          <label><span>所属图层</span><select v-model="unitForm.layer_id" required @change="onLayerChange">
            <option v-for="layer in state.layers" :key="layer.id" :value="layer.id">{{ layer.name }}</option>
          </select></label>
          <label><span>责任单位</span><select v-model="unitForm.responsible_department_id">
            <option value="">未指定</option>
            <option v-for="dept in accessibleDepartments" :key="dept.id" :value="dept.id">{{ departmentLabel(dept) }}</option>
          </select></label>
          <label class="wide"><span>地址</span><input v-model="unitForm.address" /></label>
          <label><span>经度</span><input v-model="unitForm.longitude" type="number" step="0.000001" /></label>
          <label><span>纬度</span><input v-model="unitForm.latitude" type="number" step="0.000001" /></label>
          <label><span>坐标状态</span><select v-model="unitForm.coordinate_status"><option>已定位</option><option>待补充</option><option>待核定</option></select></label>
          <label><span>业务状态</span><input v-model="unitForm.status" /></label>
          <label><span>联系人</span><input v-model="unitForm.contact_name" /></label>
          <label><span>联系电话</span><input v-model="unitForm.contact_phone" /></label>
          <label><span>审核状态</span><select v-model="unitForm.audit_status"><option>待审核</option><option>已审核</option><option>退回修改</option></select></label>
          <label class="wide"><span>扩展属性 JSON</span><textarea v-model="unitForm.attributes" rows="4"></textarea></label>
          <label class="wide"><span>备注</span><textarea v-model="unitForm.remark" rows="3"></textarea></label>
        </div>
        <section v-if="activeSpecializedTable" class="specialized">
          <h4>{{ activeSpecializedTable.label }}专项字段</h4>
          <div class="form-grid">
            <label v-for="field in activeSpecializedTable.fields" :key="field.name">
              <span>{{ field.label }}</span>
              <input v-model="unitForm.specialized[field.name]" :type="field.type === 'TEXT' ? 'text' : 'number'" />
            </label>
          </div>
        </section>
        <footer>
          <button v-if="unitForm.id" class="danger" type="button" @click="archiveUnit">归档</button>
          <button class="primary" type="submit">保存</button>
        </footer>
      </form>
    </div>

    <div v-if="userDialogOpen" class="modal-backdrop">
      <form class="modal" @submit.prevent="saveUser">
        <header>
          <h3>{{ userForm.id ? '编辑用户' : '新增用户' }}</h3>
          <button type="button" @click="userDialogOpen = false">关闭</button>
        </header>
        <div class="form-grid single">
          <label><span>登录名</span><input v-model="userForm.username" required /></label>
          <label><span>姓名</span><input v-model="userForm.display_name" required /></label>
          <label><span>电话</span><input v-model="userForm.phone" /></label>
          <label><span>部门</span><select v-model="userForm.department_id"><option value="">未分配</option><option v-for="dept in state.departments" :key="dept.id" :value="dept.id">{{ departmentLabel(dept) }}</option></select></label>
          <label><span>角色</span><select v-model="userForm.role_id"><option v-for="role in state.roles" :key="role.id" :value="role.id">{{ role.name }}</option></select></label>
          <label><span>密码</span><input v-model="userForm.password" :required="!userForm.id" type="password" placeholder="编辑时留空则不修改" /></label>
          <label><span>确认密码</span><input v-model="userForm.confirm_password" :required="!userForm.id" type="password" placeholder="请再次输入密码" /></label>
        </div>
        <footer>
          <button class="primary" type="submit">保存</button>
        </footer>
      </form>
    </div>

    <div v-if="departmentDialogOpen" class="modal-backdrop">
      <form class="modal" @submit.prevent="saveDepartment">
        <header>
          <h3>{{ departmentForm.id ? '编辑部门' : '新增部门' }}</h3>
          <button type="button" @click="departmentDialogOpen = false">关闭</button>
        </header>
        <div class="form-grid single">
          <label><span>区域</span><select v-model="departmentForm.region"><option>净月</option><option>南关</option></select></label>
          <label><span>部门名称</span><input v-model="departmentForm.name" required /></label>
          <label><span>职责</span><textarea v-model="departmentForm.duty" rows="3"></textarea></label>
        </div>
        <footer>
          <button v-if="departmentForm.id" class="danger" type="button" @click="deleteDepartment">删除</button>
          <button class="primary" type="submit">保存</button>
        </footer>
      </form>
    </div>
  </main>
</template>
