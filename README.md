# Self System Todo

> 个人任务管理系统 · 笔记本理念的多视图 Todo 应用

一个面向个人的全栈任务管理应用，把「任务 / 清单 / 检查单 / 周期性笔记 / 自由便签 / 统计」整合在同一套数据里，用工作台 + 年 / 月 / 周视图 + 自由便签三条线分别处理短期执行、中长期规划和随手记录。

后端 FastAPI + SQLAlchemy + MySQL，前端 Vue 3 + Element Plus + Vite，全部手写，无低代码。

![项目预览图，加载失败请开启代理](https://cdn.jsdelivr.net/gh/dancehole/image@main/danceholeLabs/project-todo.png)

---

## 功能清单

| 模块 | 能力 |
|---|---|
| **任务（Todo）** | 标题 / 正文（Markdown）、优先级 P0–P3、四象限、工作量类型（短期 / 中期 / 长期 / 周期 / 定时）、7 种完成状态、里程碑、计划 / 开始 / 完成时间、进展 + 完成日志、父子任务层级、附件、标签、归档、删除 |
| **清单（List）** | 任意创建；类型分 `todo`（进工作台 + 可排日历）和 `record`（只进日历，不判逾期）；每条任务归属一个清单 |
| **检查单模板（Checklist）** | 可复用的条目模板；从模板一键"实例化"生成若干任务，适合周报 / 复盘 / 晨间流程 |
| **工作台** | 未排期 / 今日到期 / 逾期任务聚合，支持 inbox=true 过滤 |
| **周视图** | 甘特 + 日历 + 时间轴三种展示 |
| **月视图** | 日历 + 时间轴 |
| **年视图** | 12 个月日历；顶部 3 个最近月的周期性笔记入口 |
| **周期性笔记** | 年 / 月 / 周 三种 scope，每种 scope × kind（plan / summary / goal / review）唯一组合；正文 Markdown |
| **自由便签** | 单表存储，无分组；正文首段即标题；JSON 内嵌标签；自动保存（输入后 700 ms 防抖）；编辑器/预览单按钮切换；PC 左右分栏、移动端列表 / 编辑双页；可一键转 Todo 或日历 |
| **统计** | 完成率、平均时长、按清单分布、周月汇总 |
| **附件** | 上传到本地 `uploads/`，记录文件元信息，跟随任务级联删除 |

## 技术栈

### 后端
| 依赖 | 版本 | 用途 |
|---|---|---|
| Python | 3.10 | 运行时 |
| FastAPI | 0.104.1 | Web 框架 + 自动 OpenAPI 文档 |
| Uvicorn | 0.24.0 | ASGI 服务器 |
| SQLAlchemy | 2.0.23 | ORM + 自动建表 + 迁移 |
| PyMySQL | 1.1.0 | MySQL 驱动 |
| python-multipart | 0.0.6 | 附件上传 |
| Pydantic | 2.5.0 | 请求 / 响应 schema |
| pydantic-settings | 2.1.0 | `.env` 加载 |
| cryptography | 41.0.7 | PyMySQL 可选依赖 |

### 前端
| 依赖 | 版本 | 用途 |
|---|---|---|
| Vue | 3.3.8 | 组合式 API |
| Vue Router | 4.2.5 | 路由 |
| Element Plus | 2.4.4 | UI 组件库 |
| @element-plus/icons-vue | 2.3.1 | 图标 |
| Axios | 1.6.0 | HTTP |
| Marked | 9.1.6 | Markdown 渲染 |
| Day.js | 1.11.10 | 日期处理 |
| Vite | 5.0.0 | 开发服务器 / 构建 |
| @vitejs/plugin-vue | 4.5.0 | Vue SFC |

### 数据库
- MySQL 8.0+（字符集 `utf8mb4`）

---

## 目录结构

```
self-system-todo/
├── backend/
│   ├── main.py              # FastAPI 入口，注册所有路由 + uvicorn.run
│   ├── models.py            # SQLAlchemy 模型（枚举 + 8 张表）
│   ├── schemas.py           # Pydantic 请求/响应 schema
│   ├── crud.py              # 所有数据库读写
│   ├── database.py          # 引擎 / SessionLocal / BaseModel
│   │                        #   ensure_schema() 启动时自动迁移
│   ├── config.py            # pydantic-settings 读取 .env
│   ├── requirements.txt
│   ├── .env.example
│   └── .venv/               # 本地虚拟环境（不入库）
│
├── frontend/
│   ├── src/
│   │   ├── views/           # 路由级页面（见"前端页面路由"）
│   │   ├── components/      # TaskEditor / TaskDetail / TaskList / WeekView / ...
│   │   ├── utils/api.js     # axios 实例 + 所有 API 封装
│   │   ├── router/          # Vue Router 配置
│   │   ├── App.vue
│   │   └── main.js
│   ├── vite.config.js       # dev port 3002，代理 /api/todo → 8011
│   ├── package.json
│   └── index.html
│
├── README.md
└── .gitignore
```

## 快速开始

### 1. 准备 MySQL

```sql
CREATE DATABASE self_system
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

默认连接 `localhost:3306 / root / 123456 / self_system`。密码不同请在后端 `.env` 里改。

### 2. 启动后端

```powershell
cd backend

# （首次）建虚拟环境 + 装依赖
py -3.10 -m venv .venv
.\.venv\Scripts\activate          # PowerShell
pip install -r requirements.txt

# （可选）复制 .env.example → .env 并改 DB_PASSWORD
Copy-Item .env.example .env

# 启动（端口 8011）
.\.venv\Scripts\python.exe main.py
```

- API 根：`http://localhost:8011/api/todo/`
- Swagger：`http://localhost:8011/api/todo/docs`
- ReDoc：`http://localhost:8011/api/todo/redoc`

> 首次启动 `ensure_schema()` 会自动建表并对旧表结构做非破坏性迁移（字段增删 / 数据搬移），不需要手动 SQL。

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

开发服务器在 `http://localhost:3002`。Vite 已配置代理把 `/api/todo/*` 转到 `http://localhost:8011`。

### 4. 生产构建

```powershell
cd frontend
npm run build
# 产物在 frontend/dist/，可丢到任何静态托管
```

### 端口速查

| 进程 | 端口 | 说明 |
|---|---|---|
| MySQL | 3306 | `DB_PORT` |
| 后端 FastAPI | 8011 | `uvicorn.run(port=8011)` |
| 前端 Vite dev | 3002 | `vite.config.js > server.port` |
| API 前缀 | — | `/api/todo`（`API_PREFIX`） |

---

## 数据库

### 表一览

| 表名 | 模型 | 说明 |
|---|---|---|
| `self_system_todo_lists` | `TodoList` | 清单（todo / record 两种类型） |
| `self_system_todo` | `TodoTask` | 任务主体，自引用父子 |
| `self_system_todo_attachments` | `TodoAttachment` | 任务附件 |
| `self_system_todo_tags` | `TodoTag` | 任务标签 |
| `self_system_todo_checklists` | `Checklist` | 检查单模板 |
| `self_system_todo_checklist_items` | `ChecklistItem` | 模板条目 |
| `self_system_todo_notes` | `TodoNote` | 周期笔记（年/月/周 × kind） |
| `self_system_notes` | `Note` | 自由便签（单表，无分组） |

### 关键枚举值（与前端下拉联动）

**`PriorityLevel`** `P0 / P1 / P2 / P3`

**`QuadrantType`** `重要紧急 / 重要不紧急 / 紧急不重要 / 不重要不紧急`

**`WorkloadType`** `短期任务 / 中期任务 / 长期任务 / 周期任务 / 定时任务`

**`TaskStatus`** `未开始 / 计划中 / 进行中 / 完成部分（挂起） / 已完成 / 已放弃 / 已挂起（停滞）`

**`ListType`** `todo`（进工作台 + 可排日历）/ `record`（只进日历，不判逾期）

**周期笔记 scope** `year / month / week`，period 形如 `2026` / `2026-11` / `2026-W45`

**周期笔记 kind** `plan / summary / goal / review`（同一 scope+period 下 kind 唯一）

### 自由便签（`self_system_notes`）

极简单表：

| 列 | 类型 | 说明 |
|---|---|---|
| `id` | INT PK AUTO_INCREMENT | — |
| `content` | TEXT | 正文 Markdown；**首段（到空行为止）作为标题**（前后端一致推导，不存独立 title 字段） |
| `pinned` | BOOLEAN DEFAULT 0 | 是否置顶 |
| `tags` | JSON | 数组，元素形如 `{"tag_name":"xx", "tag_color":"#xxx"}`；无独立标签表 |
| `created_at` / `updated_at` | DATETIME | — |

- 排序：`pinned DESC, updated_at DESC, id DESC`
- 搜索：`content.ilike(%keyword%)`
- 转 Todo：后端把正文首段当任务标题，正文整体塞进 Todo.content，原便签删除

### 自动迁移（`ensure_schema`）

后端启动时 `database.ensure_schema()` 会：

1. `Base.metadata.create_all(engine)` 首次建表
2. 旧表结构增量修正：补字段 / DROP 已废弃列 / 数据搬移
3. 已识别的历史迁移：
   - 旧三表 `self_system_note_groups / self_system_sticky_notes / self_system_sticky_note_tags` → 单表 `self_system_notes`
   - 便签精简：删 `title / group_name / color`，原 `title` 拼回 `content` 首段

所以**正常情况你永远不用手动跑 SQL**。

---

## API 总览

所有路由挂在 `/api/todo/` 前缀下。下面按 OpenAPI tag 分组列出主要端点，参数和响应字段请以 `http://localhost:8011/api/todo/docs` 的最新 Swagger 为准。

### Root
| Method | Path | 说明 |
|---|---|---|
| GET | `/` | 健康检查 |

### Tasks
| Method | Path | 说明 |
|---|---|---|
| POST | `/tasks/` | 创建任务 |
| GET | `/tasks/` | 列表（支持 `keyword` / `list_id` / `status` / `priority` / `is_archived` / `calendar_only` / `inbox` / `parent_id` / `page` / `page_size`） |
| GET | `/tasks/workbench` | 工作台：未排期 + 今日到期 + 逾期 |
| GET | `/tasks/range` | `?start=YYYY-MM-DD&end=YYYY-MM-DD&only_parent=true&calendar_only=true` |
| GET | `/tasks/today` / `/week` / `/month` | 快捷时间窗 |
| GET | `/tasks/archived` | 已归档 |
| GET | `/tasks/year-stats?year=2026` | 年度统计 |
| GET | `/tasks/tree` / `/tasks/{id}/tree` | 父子树 |
| GET | `/tasks/{id}` | 单任务 |
| PUT | `/tasks/{id}` | 全量更新 |
| DELETE | `/tasks/{id}` | 删除（级联附件 + 标签） |
| PATCH | `/tasks/{id}/status` | 只改状态 |
| PATCH | `/tasks/{id}/complete` | 一键完成（写 end_time + 状态） |
| POST | `/tasks/{id}/archive` / `/unarchive` | 归档 / 取消归档 |

### Lists
| Method | Path | 说明 |
|---|---|---|
| GET | `/lists/` | 所有清单 |
| POST | `/lists/` | 新建 |
| PUT | `/lists/{id}` | 更新 |
| DELETE | `/lists/{id}` | 删除（级联任务） |

### Checklists（检查单模板）
| Method | Path | 说明 |
|---|---|---|
| GET / POST | `/checklists/` | 列表 / 新建 |
| GET / PUT / DELETE | `/checklists/{id}` | 模板本身 |
| POST | `/checklists/{id}/items` | 加条目 |
| PUT | `/checklist-items/{id}` | 改条目 |
| DELETE | `/checklist-items/{id}` | 删条目 |
| POST | `/checklists/{id}/instantiate` | 把模板条目批量生成 TodoTask |

### Periodic Notes（年 / 月 / 周 笔记）
| Method | Path | 说明 |
|---|---|---|
| GET | `/periodic-notes/?scope=week&period=2026-W47` | 取一条 |
| PUT | `/periodic-notes/` | upsert（scope+period+kind 唯一） |
| GET | `/periodic-notes/year-overview?year=2026` | 年视图聚合（每个月的 plan/summary/goal/review） |

### Notes（自由便签）
| Method | Path | 说明 |
|---|---|---|
| GET | `/notes/?keyword=&page=&page_size=` | 列表（置顶优先，更新时间倒序） |
| POST | `/notes/` | 新建（content 必填，tags / pinned 可选） |
| GET | `/notes/{id}` | 详情 |
| PUT | `/notes/{id}` | 全量更新 |
| DELETE | `/notes/{id}` | 删除 |
| POST | `/notes/{id}/convert` | `{ "add_to_calendar": true/false, "target_list_id": null }` — 转 Todo / 日历，原便签删除 |

### Stats / Attachments / Tags
| Method | Path | 说明 |
|---|---|---|
| GET | `/stats/` | 统计 |
| POST / GET | `/tasks/{id}/attachments/` | 上传 / 列出 |
| DELETE | `/attachments/{id}` | 删除 |
| POST / GET | `/tasks/{id}/tags/` | 加 / 列标签 |
| DELETE | `/tags/{id}` | 删除 |

---

## 前端页面路由

| 路径 | 组件 | 说明 |
|---|---|---|
| `/` | `Workbench.vue` | 工作台（未排期 + 今日 + 逾期） |
| `/year` | `YearView.vue` | 年视图，内嵌周期笔记面板 |
| `/month` | `MonthView.vue` | 月视图 |
| `/week` | `WeekView.vue` | 周视图（甘特 / 日历 / 时间轴） |
| `/archive` | `ArchiveView.vue` | 归档 |
| `/checklists` | `ChecklistView.vue` | 检查单模板管理 |
| `/checklists/invoke/:id` | `ChecklistInvoke.vue` | 从模板实例化 |
| `/sticky-notes` | `StickyNotes.vue` | 自由便签 |

路由外的共用组件：`TaskEditor / TaskDetail / TaskList / TaskStats / NotesPanel / ListFilter`。

---

## 环境变量

后端从 `backend/.env` 读取，缺省值见 `backend/config.py`。

```env
# ====== 数据库 ======
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=123456
DB_NAME=self_system

# ====== API ======
API_PREFIX=/api/todo
# CORS_ORIGINS 是 JSON 字符串，注意方括号和逗号
CORS_ORIGINS=["http://localhost:3002","https://todo.dancehole.cn","https://dancehole.cn"]

# ====== 文件上传 ======
UPLOAD_DIR=./uploads
MAX_FILE_SIZE=10485760   # 10 MB
```

字段说明：

| 字段 | 类型 | 默认 | 备注 |
|---|---|---|---|
| `DB_HOST` | str | `localhost` | MySQL 主机 |
| `DB_PORT` | int | `3306` | |
| `DB_USER` | str | `root` | |
| `DB_PASSWORD` | str | `123456` | |
| `DB_NAME` | str | `self_system` | 必须先在 MySQL 里建库 |
| `API_PREFIX` | str | `/api/todo` | 前端 axios baseURL 必须同步 |
| `CORS_ORIGINS` | JSON str | `["http://localhost:3002"]` | 后端返回的 origin 列表 |
| `UPLOAD_DIR` | path | `./uploads` | 相对 backend 目录 |
| `MAX_FILE_SIZE` | int | `10485760` | 字节 |

> `.env` 已在 `.gitignore` 中；改完记得重启后端。

---

## 常见问题

### 后端启动报 `Can't connect to MySQL server`
- 先在本地把 MySQL 跑起来；
- 检查 `backend/.env` 的 `DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME` 是否和 MySQL 一致；
- 确认库已建好：`CREATE DATABASE self_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`

### 后端启动报 `SyntaxError` / 导入错误
- 确认 Python 版本 3.10+（已在 `.venv` 中固定）；
- 用 `.\.venv\Scripts\activate` 激活虚拟环境后再运行，避免用全局 Python。

### 端口被占用
PowerShell：

```powershell
# 查出占用 8011 / 3002 的进程
netstat -ano | findstr ":8011 :3002"

# 结束进程（把 PID 换成上一步看到的）
Stop-Process -Id <PID> -Force
```

### PowerShell 不允许 `.ps1` 脚本执行
`.venv\Scripts\activate.ps1` 是签名脚本。PowerShell 默认会拒绝，执行一次下面这条即可（不影响系统安全）：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

或者手动用：`.\.venv\Scripts\python.exe main.py`（不激活也能跑）。

### 前端 `npm install` 慢
切换镜像：

```powershell
npm config set registry https://registry.npmmirror.com
```

### 跨域报错
开发模式 Vite 已代理 `/api/todo/*`，一般不会遇到。如果把前端部署到别的域名，记得把 `CORS_ORIGINS` 加上那个 origin（JSON 数组格式），然后重启后端。

### 便签卡片标题为什么不是独立字段？
产品决策：便签定位"随手记"，标题不应当是一个必须单独维护的字段。前端展示时用 `content` 的**首段（到空行为止）**作为标题并自动裁掉 Markdown 标记，后端转 Todo 时 `note_title()` 也按同一规则取首段。数据库因此只存 `content` 一列。

### 便签分组功能去哪了？
已整体移除。历史上的 `NoteGroup` / `StickyNoteTag` 两张表在迁移时会被自动 DROP；迁移逻辑见 `backend/database.py > ensure_schema`。

---

## 部署

### 前端（静态托管）

1. `npm run build` 生成 `dist/`
2. 丢到 Nginx / GitHub Pages / 任意静态 CDN
3. 生产环境 API 地址建议用同源或反向代理；必须跨域时同时在后端 `CORS_ORIGINS` 里加域名

### 后端

- 开发：`python main.py` 已用 uvicorn 直接起；
- 生产：建议 `uvicorn main:app --host 0.0.0.0 --port 8011 --workers 4`，或套一层 systemd / Windows 服务 / Docker；
- `.env` 保持在后端目录，不要进版本库。

### 当前线上

- 前端：`https://todo.dancehole.cn`、主站子路径 `https://dancehole.cn/system/todo/`
- 后端：`https://dancehole.cn/api/todo/`

---

## 数据库自动迁移机制

这是项目特有的一个小设计，值得提一下：

每次后端启动都会跑 `database.ensure_schema()`，干三件事：

1. `Base.metadata.create_all(engine)` — 首次建表
2. 对已知的"旧版结构"做列级修正：`inspect(engine).get_columns(...)` 对比 model 期望字段，缺的补、废弃的删
3. 对历史大迁移（比如便签三表合一）做一次性数据搬移 + DROP

迁移都包在 `engine.begin()` 事务里，不会中途把表留成半残状态。新的"破 schema"改法，**写 model + 启动后端**就够了，不用手动改 MySQL。

---

## 开发路线图

- [ ] 复盘功能（周复盘 / 月复盘 / 季度复盘）
- [ ] 任务模板 + 批量创建
- [ ] 数据导出（JSON / CSV / Markdown 周计划）
- [ ] 移动端 PWA + 离线缓存
- [ ] 截止日 / 计划时间到期提醒（站内 + 邮件 / 飞书）
- [ ] 任务与其他系统数据关联（日历同步 / 飞书任务 / GitHub issue）
- [ ] 多用户 / 登录鉴权（当前单用户、无登录）

---

## 许可证

MIT License

## 作者

Self System Todo Team
