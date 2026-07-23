# AlexiuAdmin

AlexiuAPP 后台的 Vue 迁移 MVP。

## 当前完成范围

- Vue3 + Vite + TypeScript 工程骨架
- 登录页
- 工作台统计
- 点位中心：查询、新增、编辑、归档
- 用户权限：用户列表、新增、编辑
- 导入治理：源表导入状态
- 审计日志
- 迁移计划页
- 接入现有 `AlexiuAPP` Python API

## 启动

推荐只启动 Python 后端，然后通过同源 `/admin/` 使用 Vue 后台：

```powershell
cd E:\UserData\Alexiu\Documents\AlexiuGIS\AlexiuAPP
python app.py
```

访问：

```text
http://127.0.0.1:8000/admin/
```

当前可用账号：

```text
用户名：admin
密码：admin12345
```

如果要继续开发 Vue 前端源码，也可以另开开发服务器：

```powershell
cd E:\UserData\Alexiu\Documents\AlexiuGIS\AlexiuAdmin
powershell -ExecutionPolicy Bypass -File .\dev.ps1
```

开发服务器地址是：

```text
http://127.0.0.1:5173
```

## 构建验证

```powershell
cd E:\UserData\Alexiu\Documents\AlexiuGIS\AlexiuAdmin
.\build.ps1
```

如果 PowerShell 提示脚本执行策略限制，可以用：

```powershell
powershell -ExecutionPolicy Bypass -File .\dev.ps1
```

## API 配置

开发环境使用 `.env.development`：

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

旧后端已为本地开发端口 `5173` 增加 CORS 兼容，迁移期可直接联调。
