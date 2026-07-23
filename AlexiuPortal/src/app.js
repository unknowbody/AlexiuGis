const { computed, createApp, nextTick, onMounted, onUnmounted, reactive, ref } = Vue;

const DEFAULT_CENTER = { lng: 125.431, lat: 43.797 };
const DEFAULT_ZOOM = 14;
const MAP_SIZE = 256;
const MIN_ZOOM = 10;
const MAX_ZOOM = 18;
const POPOVER_WIDTH = 360;
const POPOVER_MAX_HEIGHT = 420;

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function layerClass(name) {
  const text = String(name || '');
  if (text.includes('重点单位')) return 'keyunit';
  if (text.includes('视频监控')) return 'video';
  if (text.includes('救援') || text.includes('抢险') || text.includes('应急队伍')) return 'team';
  if (text.includes('避难场所')) return 'shelter';
  if (text.includes('物资仓库')) return 'warehouse';
  if (text.includes('地下空间') || text.includes('安全空间')) return 'space';
  if (text.includes('危房') || text.includes('隐患') || text.includes('危险') || text.includes('风险')) return 'danger';
  if (text.includes('积水') || text.includes('易涝') || text.includes('内涝')) return 'flood';
  return 'unknown';
}

function hiddenLayer(name) {
  return ['keyunit', 'video'].includes(layerClass(name));
}

function visualForLayer(name) {
  const cls = layerClass(name);
  const map = {
    team: { cls, iconClass: 'fas fa-hard-hat', label: '救援队伍' },
    shelter: { cls, iconClass: 'fas fa-campground', label: '避难场所' },
    warehouse: { cls, iconClass: 'fas fa-warehouse', label: '物资仓库' },
    space: { cls, iconClass: 'fas fa-dungeon', label: '地下空间' },
    flood: { cls, iconClass: 'fas fa-water', label: '易涝点' },
    danger: { cls, iconClass: 'fas fa-house-damage', label: '危房隐患' },
    keyunit: { cls, icon: '重', label: '重点单位' },
    video: { cls, icon: '视', label: '视频监控' },
    unknown: { cls, icon: '点', label: name || '其他资源' },
  };
  return map[cls] || map.unknown;
}

function lngLatToWorldPixel(lng, lat, zoom) {
  const sinLat = Math.sin((lat * Math.PI) / 180);
  const scale = MAP_SIZE * Math.pow(2, zoom);
  return {
    x: ((lng + 180) / 360) * scale,
    y: (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale,
  };
}

function worldPixelToLngLat(x, y, zoom) {
  const scale = MAP_SIZE * Math.pow(2, zoom);
  const lng = (x / scale) * 360 - 180;
  const n = Math.PI - (2 * Math.PI * y) / scale;
  const lat = (Math.atan(Math.sinh(n)) * 180) / Math.PI;
  return { lng, lat: clamp(lat, -85.05112878, 85.05112878) };
}

async function api(path) {
  const response = await fetch(path, { credentials: 'same-origin' });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || '请求失败');
  return data;
}

createApp({
  setup() {
    const mapEl = ref(null);
    const state = reactive({
      layers: [],
      units: [],
      visibleLayerIds: new Set(),
      activeUnit: null,
      keyword: '',
      baseStyle: 'standard',
      center: { ...DEFAULT_CENTER },
      zoom: DEFAULT_ZOOM,
      tiles: [],
      tileStatus: '',
      nowTime: '--:--:--',
      nowDate: '---- -- --',
      weather: '天气加载中',
      temperature: '--℃',
      layerPanelOpen: false,
      basePanelOpen: false,
      loading: true,
      error: '',
      dragging: false,
    });

    let dragState = null;
    let dragFrame = 0;
    let dragPoint = null;
    let timer;

    const isMobileEntry = document.body.classList.contains('mobile-entry');
    const tdtToken = new URLSearchParams(location.search).get('tk')
      || new URLSearchParams(location.search).get('apikey')
      || localStorage.getItem('tianditu_tk')
      || 'fdbeee0a1f3871a7b424c902d85ec90c';

    const visibleLayers = computed(() => state.layers.filter((layer) => !hiddenLayer(layer.name)));

    const visibleUnits = computed(() => {
      const keyword = state.keyword.trim();
      return state.units.filter((unit) => {
        const visible = state.visibleLayerIds.has(String(unit.layer_id));
        const hasCoordinate = Number.isFinite(Number(unit.longitude)) && Number.isFinite(Number(unit.latitude));
        const matched = !keyword || [
          unit.name,
          unit.address,
          unit.unit_type,
          unit.layer_name,
          unit.contact_name,
          unit.responsible_department,
        ].some((item) => String(item || '').includes(keyword));
        return visible && hasCoordinate && matched;
      });
    });

    const layerRows = computed(() => {
      const counts = new Map(visibleLayers.value.map((layer) => [String(layer.id), { total: 0, located: 0 }]));
      state.units.forEach((unit) => {
        const key = String(unit.layer_id);
        if (!counts.has(key)) counts.set(key, { total: 0, located: 0 });
        const item = counts.get(key);
        item.total += 1;
        if (Number.isFinite(Number(unit.longitude)) && Number.isFinite(Number(unit.latitude))) item.located += 1;
      });
      return visibleLayers.value.map((layer) => ({
        ...layer,
        visual: visualForLayer(layer.name),
        count: counts.get(String(layer.id)) || { total: 0, located: 0 },
        active: state.visibleLayerIds.has(String(layer.id)),
      }));
    });

    const markers = computed(() => {
      if (!mapEl.value) return [];
      const rect = mapEl.value.getBoundingClientRect();
      const center = lngLatToWorldPixel(state.center.lng, state.center.lat, state.zoom);
      return visibleUnits.value.map((unit) => {
        const point = lngLatToWorldPixel(Number(unit.longitude), Number(unit.latitude), state.zoom);
        const visual = visualForLayer(unit.layer_name || unit.unit_type || '');
        return {
          unit,
          visual,
          x: Math.round(rect.width / 2 + point.x - center.x),
          y: Math.round(rect.height / 2 + point.y - center.y),
          active: state.activeUnit && String(state.activeUnit.id) === String(unit.id),
        };
      });
    });

    const activePopoverStyle = computed(() => {
      if (!state.activeUnit || !mapEl.value) return { display: 'none' };
      const marker = markers.value.find((item) => String(item.unit.id) === String(state.activeUnit.id));
      if (!marker) return { display: 'none' };

      const rect = mapEl.value.getBoundingClientRect();
      const width = Math.min(POPOVER_WIDTH, rect.width - 32);
      const gap = 16;
      const sideSpace = 16;
      const topLimit = 88;
      const bottomLimit = Math.max(topLimit + 120, rect.height - sideSpace);
      let left = marker.x + gap;
      let top = marker.y - 18;

      if (left + width + sideSpace > rect.width) left = marker.x - width - gap;
      left = clamp(left, sideSpace, Math.max(sideSpace, rect.width - width - sideSpace));
      top = clamp(top, topLimit, Math.max(topLimit, bottomLimit - POPOVER_MAX_HEIGHT));

      return {
        left: `${Math.round(left)}px`,
        top: `${Math.round(top)}px`,
        width: `${Math.round(width)}px`,
      };
    });

    const activeFields = computed(() => {
      const unit = state.activeUnit;
      if (!unit) return [];
      return [
        ['类型', valueOf(unit.unit_type, unit.layer_name)],
        ['地址', valueOf(unit.address)],
        ['联系人', valueOf(unit.contact_name)],
        ['联系方式', valueOf(unit.contact_phone)],
        ['状态', valueOf(unit.status)],
        ['所属单位', valueOf(unit.responsible_department)],
        ['坐标', formatCoordinate(unit)],
      ];
    });

    function valueOf(...values) {
      const found = values.find((item) => item !== undefined && item !== null && String(item).trim() !== '');
      return found === undefined ? '-' : found;
    }

    function formatCoordinate(unit) {
      const lng = Number(unit.longitude);
      const lat = Number(unit.latitude);
      if (!Number.isFinite(lng) || !Number.isFinite(lat)) return '-';
      return `${lng.toFixed(6)}, ${lat.toFixed(6)}`;
    }

    function baseType() {
      if (state.baseStyle === 'satellite') return 'img_w';
      if (state.baseStyle === 'terrain') return 'ter_w';
      return 'vec_w';
    }

    function labelType() {
      if (state.baseStyle === 'satellite' || state.baseStyle === 'terrain') return 'cia_w';
      return 'cva_w';
    }

    function tileUrl(type, x, y, z) {
      const server = Math.abs(x + y) % 8;
      return `https://t${server}.tianditu.gov.cn/DataServer?T=${type}&x=${x}&y=${y}&l=${z}&tk=${encodeURIComponent(tdtToken)}`;
    }

    function renderTiles() {
      if (!mapEl.value) return;
      if (!tdtToken) {
        state.tiles = [];
        state.tileStatus = '未检测到天地图 token，请在地址栏添加 ?tk=你的token';
        return;
      }

      const rect = mapEl.value.getBoundingClientRect();
      const center = lngLatToWorldPixel(state.center.lng, state.center.lat, state.zoom);
      const leftWorld = center.x - rect.width / 2;
      const topWorld = center.y - rect.height / 2;
      const startX = Math.floor((leftWorld - MAP_SIZE) / MAP_SIZE);
      const startY = Math.floor((topWorld - MAP_SIZE) / MAP_SIZE);
      const endX = Math.floor((leftWorld + rect.width + MAP_SIZE) / MAP_SIZE);
      const endY = Math.floor((topWorld + rect.height + MAP_SIZE) / MAP_SIZE);
      const tiles = [];

      for (let x = startX; x <= endX + 1; x += 1) {
        for (let y = startY; y <= endY + 1; y += 1) {
          const left = Math.round(x * MAP_SIZE - leftWorld);
          const top = Math.round(y * MAP_SIZE - topWorld);
          tiles.push({ key: `b-${state.baseStyle}-${state.zoom}-${x}-${y}`, src: tileUrl(baseType(), x, y, state.zoom), left, top });
          tiles.push({ key: `l-${state.baseStyle}-${state.zoom}-${x}-${y}`, src: tileUrl(labelType(), x, y, state.zoom), left, top });
        }
      }

      state.tiles = tiles;
      state.tileStatus = '';
    }

    function updateClock() {
      const now = new Date();
      state.nowTime = now.toLocaleTimeString('zh-CN', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
      const weekday = '日一二三四五六'[now.getDay()];
      state.nowDate = `${now.toLocaleDateString('zh-CN').replaceAll('/', '-')} 星期${weekday}`;
    }

    async function loadWeather() {
      try {
        const data = await api('/api/weather');
        state.weather = data.condition || '实时天气';
        if (data.min_temperature !== undefined && data.max_temperature !== undefined && data.min_temperature !== '' && data.max_temperature !== '') {
          state.temperature = `${data.min_temperature} ~ ${data.max_temperature}℃`;
        } else {
          state.temperature = data.temperature ? `${data.temperature}℃` : '--℃';
        }
      } catch {
        state.weather = '天气获取失败';
        state.temperature = '请检查网络';
      }
    }

    async function loadData() {
      state.loading = true;
      state.error = '';
      try {
        const [layersPayload, unitsPayload] = await Promise.all([
          api('/api/layers'),
          api('/api/units?detail=0&attributes=0'),
        ]);
        state.layers = (layersPayload.layers || []).filter((layer) => !hiddenLayer(layer.name));
        state.units = (unitsPayload.units || []).filter((unit) => !hiddenLayer(unit.layer_name || unit.unit_type || ''));
        state.visibleLayerIds = new Set(state.layers.map((layer) => String(layer.id)));
        state.activeUnit = null;
        await nextTick();
        renderTiles();
      } catch (error) {
        state.error = error.message || '资源数据加载失败';
      } finally {
        state.loading = false;
      }
    }

    function toggleLayer(layerId) {
      const id = String(layerId);
      if (state.visibleLayerIds.has(id)) state.visibleLayerIds.delete(id);
      else state.visibleLayerIds.add(id);
    }

    function showAllLayers() {
      state.visibleLayerIds = new Set(state.layers.map((layer) => String(layer.id)));
    }

    function selectUnit(unit) {
      state.activeUnit = unit;
      state.layerPanelOpen = false;
      state.basePanelOpen = false;
    }

    function setBaseStyle(style) {
      state.baseStyle = style;
      state.basePanelOpen = false;
      renderTiles();
    }

    function zoom(delta, clientX = null, clientY = null) {
      const nextZoom = clamp(state.zoom + delta, MIN_ZOOM, MAX_ZOOM);
      if (nextZoom === state.zoom || !mapEl.value) return;
      const rect = mapEl.value.getBoundingClientRect();
      const anchorX = clientX == null ? rect.width / 2 : clientX - rect.left;
      const anchorY = clientY == null ? rect.height / 2 : clientY - rect.top;
      const centerWorld = lngLatToWorldPixel(state.center.lng, state.center.lat, state.zoom);
      const anchorLngLat = worldPixelToLngLat(centerWorld.x + anchorX - rect.width / 2, centerWorld.y + anchorY - rect.height / 2, state.zoom);
      const nextAnchorWorld = lngLatToWorldPixel(anchorLngLat.lng, anchorLngLat.lat, nextZoom);
      const nextCenterWorld = {
        x: nextAnchorWorld.x - (anchorX - rect.width / 2),
        y: nextAnchorWorld.y - (anchorY - rect.height / 2),
      };
      state.zoom = nextZoom;
      state.center = worldPixelToLngLat(nextCenterWorld.x, nextCenterWorld.y, nextZoom);
      renderTiles();
    }

    function resetMap() {
      state.center = { ...DEFAULT_CENTER };
      state.zoom = DEFAULT_ZOOM;
      renderTiles();
    }

    function onWheel(event) {
      event.preventDefault();
      zoom(event.deltaY < 0 ? 1 : -1, event.clientX, event.clientY);
    }

    function onPointerDown(event) {
      if (event.target.closest('button, input, .panel, .popover, .drawer, .floating-tools')) return;
      if (!mapEl.value) return;
      event.preventDefault();
      window.getSelection?.()?.removeAllRanges?.();
      mapEl.value.setPointerCapture?.(event.pointerId);
      state.dragging = true;
      dragPoint = null;
      dragState = {
        pointerId: event.pointerId,
        x: event.clientX,
        y: event.clientY,
        center: { ...state.center },
      };
    }

    function applyDragPoint() {
      if (!dragState || !dragPoint) return;
      const centerWorld = lngLatToWorldPixel(dragState.center.lng, dragState.center.lat, state.zoom);
      state.center = worldPixelToLngLat(centerWorld.x - (dragPoint.x - dragState.x), centerWorld.y - (dragPoint.y - dragState.y), state.zoom);
      renderTiles();
    }

    function onPointerMove(event) {
      if (!dragState || dragState.pointerId !== event.pointerId || !mapEl.value) return;
      event.preventDefault();
      dragPoint = { x: event.clientX, y: event.clientY };
      if (dragFrame) return;
      dragFrame = requestAnimationFrame(() => {
        dragFrame = 0;
        applyDragPoint();
      });
    }

    function finishDrag() {
      if (dragFrame) {
        cancelAnimationFrame(dragFrame);
        dragFrame = 0;
      }
      applyDragPoint();
      dragPoint = null;
      dragState = null;
      state.dragging = false;
      window.getSelection?.()?.removeAllRanges?.();
    }

    function onPointerUp(event) {
      if (dragState && mapEl.value) mapEl.value.releasePointerCapture?.(event.pointerId);
      finishDrag();
    }

    function closeDetails() {
      state.activeUnit = null;
    }

    function onResize() {
      renderTiles();
    }

    onMounted(async () => {
      updateClock();
      timer = setInterval(updateClock, 1000);
      await Promise.all([loadData(), loadWeather()]);
      window.addEventListener('resize', onResize);
    });

    onUnmounted(() => {
      clearInterval(timer);
      window.removeEventListener('resize', onResize);
      if (dragFrame) cancelAnimationFrame(dragFrame);
    });

    return {
      activeFields,
      activePopoverStyle,
      closeDetails,
      isMobileEntry,
      layerRows,
      loadData,
      mapEl,
      markers,
      onPointerDown,
      onPointerMove,
      onPointerUp,
      onWheel,
      resetMap,
      selectUnit,
      setBaseStyle,
      showAllLayers,
      state,
      toggleLayer,
      visualForLayer,
      zoom,
    };
  },
  template: `
    <main class="portal">
      <header class="topbar">
        <section class="brand">
          <div class="brand-mark">M</div>
          <div>
            <strong>应急救援一图通达</strong>
            <span>{{ isMobileEntry ? '移动资源地图' : '资源管理首页' }}</span>
          </div>
        </section>
        <label class="search">
          <span>⌕</span>
          <input v-model="state.keyword" type="search" placeholder="搜索资源名称 / 地址 / 关键字" />
        </label>
        <section class="meta">
          <div><strong>{{ state.nowTime }}</strong><span>{{ state.nowDate }}</span></div>
          <div><strong>{{ state.weather }}</strong><span>{{ state.temperature }}</span></div>
        </section>
      </header>

      <section
        ref="mapEl"
        class="map-shell"
        :class="{ dragging: state.dragging }"
        @wheel="onWheel"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
      >
        <div class="tile-layer">
          <img v-for="tile in state.tiles" :key="tile.key" :src="tile.src" :style="{ left: tile.left + 'px', top: tile.top + 'px' }" alt="" @error="state.tileStatus = '天地图加载失败，请检查 tk 是否有效'" />
        </div>
        <div class="map-grid"></div>
        <div v-if="state.tileStatus" class="tile-status">{{ state.tileStatus }}</div>

        <aside class="panel resource-panel">
          <div class="panel-title">资源图层</div>
          <button class="layer-row all" type="button" @click="showAllLayers">
            <strong><i class="layer-icon unknown">全</i>全部资源</strong>
            <span>{{ state.units.length }}</span>
          </button>
          <button v-for="layer in layerRows" :key="layer.id" class="layer-row" :class="{ dimmed: !layer.active }" type="button" @click="toggleLayer(layer.id)">
            <strong>
              <i v-if="layer.visual.iconClass" class="layer-icon" :class="[layer.visual.cls, layer.visual.iconClass]" aria-hidden="true"></i>
              <i v-else class="layer-icon" :class="layer.visual.cls">{{ layer.visual.icon }}</i>
              {{ layer.visual.label }}
            </strong>
            <span>{{ layer.count.total }}</span>
          </button>
        </aside>
        <div class="marker-layer">
          <button
            v-for="marker in markers"
            :key="marker.unit.id"
            class="marker"
            :class="[marker.visual.cls, { active: marker.active }]"
            :style="{ left: marker.x + 'px', top: marker.y + 'px' }"
            type="button"
            @click.stop="selectUnit(marker.unit)"
          >
            <i v-if="marker.visual.iconClass" :class="marker.visual.iconClass" aria-hidden="true"></i>
            <span v-else>{{ marker.visual.icon }}</span>
          </button>
        </div>

        <article v-if="state.activeUnit && !isMobileEntry" class="popover" :style="activePopoverStyle">
          <button class="close" type="button" @click="closeDetails">×</button>
          <div class="detail-head">
            <i
              v-if="visualForLayer(state.activeUnit.layer_name || state.activeUnit.unit_type).iconClass"
              class="layer-icon"
              :class="[visualForLayer(state.activeUnit.layer_name || state.activeUnit.unit_type).cls, visualForLayer(state.activeUnit.layer_name || state.activeUnit.unit_type).iconClass]"
              aria-hidden="true"
            ></i>
            <i v-else class="layer-icon" :class="visualForLayer(state.activeUnit.layer_name || state.activeUnit.unit_type).cls">{{ visualForLayer(state.activeUnit.layer_name || state.activeUnit.unit_type).icon }}</i>
            <div>
              <h3>{{ state.activeUnit.name }}</h3>
              <span>{{ state.activeUnit.status || state.activeUnit.coordinate_status || '待核实' }}</span>
            </div>
          </div>
          <div class="kv">
            <template v-for="field in activeFields" :key="field[0]">
              <span>{{ field[0] }}</span>
              <strong>{{ field[1] }}</strong>
            </template>
          </div>
        </article>

        <div class="floating-tools">
          <div class="tool-wrap">
            <button type="button" aria-label="图层" title="图层" @click="state.layerPanelOpen = !state.layerPanelOpen; state.basePanelOpen = false">
              <i class="fas fa-layer-group" aria-hidden="true"></i>
            </button>
            <div v-if="state.layerPanelOpen" class="tool-panel layer-tool-panel">
              <button class="layer-menu-row" type="button" @click="showAllLayers">
                <i class="layer-icon unknown">全</i>
                <strong>全部资源</strong>
                <span>{{ state.units.length }}</span>
              </button>
              <button v-for="layer in layerRows" :key="layer.id" class="layer-menu-row" type="button" :class="{ active: layer.active }" @click="toggleLayer(layer.id)">
                <i v-if="layer.visual.iconClass" class="layer-icon" :class="[layer.visual.cls, layer.visual.iconClass]" aria-hidden="true"></i>
                <i v-else class="layer-icon" :class="layer.visual.cls">{{ layer.visual.icon }}</i>
                <strong>{{ layer.visual.label }}</strong>
                <span>{{ layer.count.total }}</span>
              </button>
            </div>
          </div>
          <div class="tool-wrap">
            <button type="button" aria-label="底图" title="底图" @click="state.basePanelOpen = !state.basePanelOpen; state.layerPanelOpen = false">
              <i class="fas fa-map" aria-hidden="true"></i>
            </button>
            <div v-if="state.basePanelOpen" class="tool-panel base-tool-panel">
              <button type="button" :class="{ active: state.baseStyle === 'standard' }" @click="setBaseStyle('standard')">标准底图</button>
              <button type="button" :class="{ active: state.baseStyle === 'satellite' }" @click="setBaseStyle('satellite')">卫星底图</button>
              <button type="button" :class="{ active: state.baseStyle === 'terrain' }" @click="setBaseStyle('terrain')">地形底图</button>
            </div>
          </div>
        </div>
      </section>

      <aside v-if="state.activeUnit && isMobileEntry" class="drawer">
        <div class="mobile-detail-title">
          <h3>{{ state.activeUnit.name }}</h3>
          <button class="close" type="button" @click="closeDetails">×</button>
        </div>
        <div class="mobile-detail-section">
          <strong>基础信息</strong>
          <div class="kv">
            <template v-for="field in activeFields" :key="field[0]">
              <span>{{ field[0] }}</span>
              <strong>{{ field[1] }}</strong>
            </template>
          </div>
        </div>
      </aside>
    </main>
  `,
}).mount('#app');
