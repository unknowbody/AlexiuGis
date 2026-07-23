# AlexiuPortal

AlexiuAPP 应用端资源地图的 Vue 改造版本，对应旧页面：

- `AlexiuAPP/resource-management.html`
- `AlexiuAPP/resource-management-mobile.html`

## 当前完成范围

- 使用 Vue 管理资源地图状态
- 同一套响应式页面覆盖桌面端和移动端
- 接入 `/api/layers`
- 接入 `/api/units?detail=0&attributes=0`
- 接入 `/api/weather`
- 支持天地图底图、缩放、拖拽、底图切换
- 支持资源图层筛选、关键字搜索、点位详情
- 桌面端显示左侧资源图层面板和右侧详情弹窗
- 移动端显示悬浮工具和底部详情抽屉

## 启动

只需要启动 Python 后端：

```powershell
cd E:\UserData\Alexiu\Documents\AlexiuGIS\AlexiuAPP
python app.py
```

访问 Vue 应用端：

```text
http://127.0.0.1:8000/portal/
```

访问 Vue 应用端移动版：

```text
http://127.0.0.1:8000/portal-mobile/
```

访问 Vue 后台管理端：

```text
http://127.0.0.1:8000/admin/
```

旧 HTML 页面暂时保留：

```text
http://127.0.0.1:8000/resource-management.html
http://127.0.0.1:8000/resource-management-mobile.html
```

## 天地图 Token

默认会使用内置测试 token。也可以通过地址栏传入：

```text
http://127.0.0.1:8000/portal/?tk=你的天地图token
```

或写入浏览器 localStorage：

```js
localStorage.setItem('tianditu_tk', '你的天地图token')
```
