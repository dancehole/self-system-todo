# Self-system-todo 数据库与导入导出说明

> 核对日期：2026-11-26  
> 核对依据：后端模型、数据库配置、实际 MySQL 表结构、API 路由及前端本地存储代码。  
> 适用范围：`Self-system-todo` 当前版本。

## 1. 结论概览

当前项目直接连接 **1 个 MySQL 数据库**：

| 配置项 | 当前值 / 说明 |
| --- | --- |
| 数据库类型 | MySQL |
| 连接方式 | SQLAlchemy + PyMySQL |
| 主机 | `localhost` |
| 端口 | `3306` |
| 数据库名 | `self_system` |
| 本项目直接管理的数据表 | 6 张 |
| 数据库配置位置 | `backend/config.py`，可由 `backend/.env` 覆盖 |

本项目直接管理的 6 张表是：

1. `self_system_todo_lists`：自定义清单。
2. `self_system_todo`：任务、子任务、记录、检查单模板及检查项。
3. `self_system_todo_tags`：任务标签。
4. `self_system_todo_attachments`：任务附件元数据。
5. `self_system_todo_notes`：年/月/周计划、总结、目标与复盘。
6. `self_system_notes`：自由便签。

除 MySQL 外，还有两类重要文件数据：

- **任务附件**：默认保存在 `backend/uploads/`。
- **知识库**：默认保存在 `Self-system/.notebooks/`，以 Markdown、文本及图片等文件形式存在，不存入 MySQL。

另外，主题、昵称、筛选状态等少量设置保存在浏览器 `localStorage`，不在数据库中。

### 导入导出是否方便

- **数据库本身：方便。** 可以使用 `mysqldump` 导出 SQL，再用 `mysql` 导入。
- **完整项目迁移：尚可，但不是一键完成。** 必须同时处理 MySQL、附件目录和知识库目录。
- **产品内导入导出：目前不完整。** 没有一键备份、整包导出、CSV/Excel 导入或导入向导。
- **API 数据交换：部分方便。** 任务、清单、计划笔记和便签可通过 API 读取 JSON，但接口默认存在分页、归档过滤等限制，不能直接视为完整备份。

---

## 2. 数据库连接与初始化

### 2.1 环境变量

`backend/config.py` 支持以下配置：

| 环境变量 | 用途 |
| --- | --- |
| `DB_HOST` | MySQL 主机 |
| `DB_PORT` | MySQL 端口 |
| `DB_USER` | 数据库用户 |
| `DB_PASSWORD` | 数据库密码 |
| `DB_NAME` | 数据库名称 |

实际连接串由这些配置组合为：

```text
mysql+pymysql://用户名:密码@主机:端口/数据库名
```

本文不记录数据库密码。部署或迁移时应通过 `.env` 配置，不建议把密码写入文档或提交到代码仓库。

### 2.2 启动时的结构维护

后端启动时会执行：

- `Base.metadata.create_all(bind=engine)`：创建缺失的数据表，但不会自动创建 MySQL 数据库本身。
- `ensure_schema()`：为已有表补充新增字段、索引及必要的旧数据结构迁移。

这套机制适合当前单人项目的增量维护，但不等同于完整的版本化数据库迁移系统。升级前仍建议先备份。

### 2.3 关联约束

代码模型声明了以下逻辑关系：

- `TodoTask.list_id → TodoList.id`
- `TodoTask.parent_id → TodoTask.id`
- `TodoTag.task_id → TodoTask.id`
- `TodoAttachment.task_id → TodoTask.id`

实际数据库核对时，未在任务、标签、附件表中检测到物理外键约束。因此，关联完整性目前主要由应用逻辑维护。手工导入数据时应保留原 ID 和关联字段，避免产生孤立记录。

---

## 3. 数据表总览与用途

| 数据表 | 对应模型 | 主要用途 |
| --- | --- | --- |
| `self_system_todo_lists` | `TodoList` | 保存自定义清单、清单颜色、类型和日历显示设置 |
| `self_system_todo` | `TodoTask` | 保存任务主数据，同时承载子任务、检查单模板、检查项和记录型内容 |
| `self_system_todo_tags` | `TodoTag` | 保存任务与标签的关联，一个任务可以有多个标签 |
| `self_system_todo_attachments` | `TodoAttachment` | 保存附件文件名、路径、类型和大小；文件二进制保存在磁盘 |
| `self_system_todo_notes` | `TodoNote` | 保存年计划/总结、月目标/复盘、周计划/总结 |
| `self_system_notes` | `Note` | 保存独立便签，正文首段作为标题，标签使用 JSON 存储 |

---

## 4. 完整字段说明

## 4.1 `self_system_todo_lists`：清单表

用于保存工作台和日历中的自定义清单。任务未关联清单时，即 `self_system_todo.list_id IS NULL`，在业务上属于“收集箱”。

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 清单唯一 ID，被任务的 `list_id` 引用 |
| `name` | VARCHAR(100) | 非空 | 清单名称 |
| `color` | VARCHAR(20) | 默认 `#409eff` | 清单颜色，用于列表圆点和筛选标识 |
| `list_type` | VARCHAR(10) | 默认 `todo` | 清单类型：`todo` 为待办，`record` 为记录 |
| `show_on_calendar` | BOOLEAN | 默认 `true` | 是否默认在日历周/月/年视图显示 |
| `sort_order` | INT | 默认 `0` | 清单手动排序值 |
| `created_at` | DATETIME | 创建时生成 | 创建时间 |
| `updated_at` | DATETIME | 更新时刷新 | 最近更新时间 |

## 4.2 `self_system_todo`：任务主表

这是项目最核心的数据表。普通任务、子任务、记录清单内容、检查单模板、检查单条目及模板生成的任务实例都保存在这里，通过 `parent_id`、`is_template`、`template_id` 等字段区分。

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 任务唯一 ID，也是子任务、标签和附件的关联依据 |
| `title` | VARCHAR(255) | 非空 | 任务标题 |
| `content` | TEXT | 可空 | 任务详情，支持 Markdown |
| `priority` | ENUM | 默认 `P2` | 优先级：P0 最高，P3 最低 |
| `quadrant` | ENUM | 可空 | 四象限分类 |
| `workload_type` | ENUM | 默认 `SHORT_TERM` | 工作量或任务周期分类 |
| `status` | ENUM | 默认 `NOT_STARTED` | 任务状态，如未开始、进行中、已完成、顺延等 |
| `is_milestone` | BOOLEAN | 默认 `false` | 是否为关键事项/里程碑 |
| `planned_time` | DATETIME | 可空 | 计划完成时间；为空表示未排期；时间段模式下也作为开始时间 |
| `start_time` | DATETIME | 可空 | 实际开始时间 |
| `end_time` | DATETIME | 可空 | 完成时间，由完成操作写入 |
| `time_end` | DATETIME | 可空 | 时间段的结束时间 |
| `reminder_offset` | INT | 可空 | 相对计划时间提前多少分钟提醒 |
| `reminder_at` | DATETIME | 可空 | 实际提醒时间；自定义提醒或同步后的提醒时间 |
| `repeat_freq` | VARCHAR(20) | 可空 | 重复频率：`daily`、`weekly`、`monthly`、`yearly` |
| `repeat_end_type` | VARCHAR(10) | 可空 | 重复结束方式：`never`、`until`、`count` |
| `repeat_until` | DATETIME | 可空 | 重复截止日期 |
| `repeat_count` | INT | 可空 | 允许重复完成的总次数 |
| `repeat_done_count` | INT | 默认 `0` | 重复任务已推进/完成的次数 |
| `progress_description` | TEXT | 可空 | 完成情况或进展描述 |
| `completion_log` | TEXT | 可空 | 完成日志 |
| `parent_id` | INT | 可空 | 父任务 ID；为空表示顶级任务；检查项也用它关联模板 |
| `list_id` | INT | 可空 | 所属清单 ID；为空表示收集箱 |
| `sort_order` | INT | 默认 `0` | 同级任务或子任务的手动排序值 |
| `is_archived` | BOOLEAN | 默认 `false` | 是否归档；归档不会删除记录 |
| `archived_at` | DATETIME | 可空 | 归档时间 |
| `is_template` | BOOLEAN | 默认 `false` | 是否为检查单模板或模板条目 |
| `template_id` | INT | 可空 | 模板生成实例时，记录来源模板 ID |
| `created_at` | DATETIME | 创建时生成 | 任务创建时间 |
| `updated_at` | DATETIME | 更新时刷新 | 最近更新时间 |

### 任务枚举值

数据库枚举保存的是英文枚举名，界面显示中文含义。

**优先级 `priority`**

| 数据库存值 | 含义 |
| --- | --- |
| `P0` | 最高优先级；日历中可显示为“重要” |
| `P1` | 重要 |
| `P2` | 普通 |
| `P3` | 较低 |

**四象限 `quadrant`**

| 数据库存值 | 中文含义 |
| --- | --- |
| `IMPORTANT_URGENT` | 重要紧急 |
| `IMPORTANT_NOT_URGENT` | 重要不紧急 |
| `NOT_IMPORTANT_URGENT` | 紧急不重要 |
| `NOT_IMPORTANT_NOT_URGENT` | 不重要不紧急 |

**工作量 `workload_type`**

| 数据库存值 | 中文含义 |
| --- | --- |
| `SHORT_TERM` | 短期任务 |
| `MEDIUM_TERM` | 中期任务 |
| `LONG_TERM` | 长期任务 |
| `PERIODIC` | 周期任务 |
| `SCHEDULED` | 定时任务 |

**状态 `status`**

| 数据库存值 | 中文含义 |
| --- | --- |
| `NOT_STARTED` | 未开始 |
| `PLANNING` | 计划中 |
| `IN_PROGRESS` | 进行中 |
| `PARTIAL_COMPLETED` | 完成部分（挂起） |
| `COMPLETED` | 已完成 |
| `ABANDONED` | 已放弃 |
| `SUSPENDED` | 已挂起（停滞） |
| `POSTPONED` | 顺延；日历界面可显示为“延期” |

## 4.3 `self_system_todo_tags`：任务标签表

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 标签记录 ID |
| `task_id` | INT | 非空 | 关联任务 ID |
| `tag_name` | VARCHAR(50) | 非空 | 标签名称 |
| `tag_color` | VARCHAR(20) | 可空 | 标签颜色 |
| `created_at` | DATETIME | 创建时生成 | 标签创建时间 |

注意：每个任务与标签的关联是一行记录，不是把全部标签存进任务表。

## 4.4 `self_system_todo_attachments`：任务附件表

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 附件记录 ID |
| `task_id` | INT | 非空 | 关联任务 ID |
| `filename` | VARCHAR(255) | 非空 | 原始文件名 |
| `filepath` | VARCHAR(500) | 非空 | 服务器上的文件路径 |
| `filetype` | VARCHAR(50) | 可空 | 文件 MIME 类型 |
| `filesize` | INT | 可空 | 文件大小，单位为字节 |
| `created_at` | DATETIME | 上传时生成 | 上传时间 |

附件记录与文件本体必须一起迁移。只导入这张表而没有复制 `uploads` 目录，会留下无法打开的附件记录。

## 4.5 `self_system_todo_notes`：周期计划与总结表

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 笔记记录 ID |
| `scope` | VARCHAR(10) | 非空 | 周期范围：`year`、`month`、`week` |
| `period` | VARCHAR(20) | 非空 | 周期标识，如 `2026`、`2026-11`、`2026-W45` |
| `kind` | VARCHAR(10) | 非空 | 内容类型：`plan`、`summary`、`goal`、`review` |
| `content` | TEXT | 可空 | 笔记正文，支持 Markdown |
| `created_at` | DATETIME | 创建时生成 | 创建时间 |
| `updated_at` | DATETIME | 更新时刷新 | 最近更新时间 |

`scope + period + kind` 有唯一约束，同一周期同一类型只保留一条记录。

## 4.6 `self_system_notes`：自由便签表

| 字段 | 类型 | 空值 / 默认值 | 用途 |
| --- | --- | --- | --- |
| `id` | INT | 主键，自增 | 便签 ID |
| `content` | TEXT | 可空 | 便签正文，支持 Markdown；首段作为显示标题 |
| `pinned` | BOOLEAN | 默认 `false` | 是否置顶 |
| `tags` | JSON | 默认空数组 | 便签标签数组，元素包含标签名和颜色 |
| `created_at` | DATETIME | 创建时生成 | 创建时间 |
| `updated_at` | DATETIME | 更新时刷新 | 最近更新时间 |

便签标签保存在本表的 JSON 字段中，与任务标签表 `self_system_todo_tags` 是两套不同结构。

---

## 5. 文件数据与浏览器数据

## 5.1 任务附件

| 项目 | 说明 |
| --- | --- |
| 默认目录 | `Self-system-todo/backend/uploads/` |
| 配置项 | `UPLOAD_DIR`，默认 `./uploads` |
| 文件命名 | 当前上传逻辑使用 `任务ID_原文件名` |
| 大小限制 | 默认单文件 10MB |
| 现有接口 | 上传、附件列表、删除 |
| 当前限制 | 未发现专用批量下载或整包导出接口 |

`UPLOAD_DIR` 是相对路径时，实际位置受后端启动目录影响；当前从 `backend` 启动，因此对应 `backend/uploads/`。

## 5.2 知识库

| 项目 | 说明 |
| --- | --- |
| 默认目录 | `Self-system/.notebooks/` |
| 配置项 | `NOTEBOOKS_DIR` |
| 存储方式 | 本地文件树，不使用 MySQL |
| 在线编辑 | Markdown、Markdown 变体和文本文件 |
| 可读取资源 | 文本、图片、PDF 等白名单类型 |
| 单文件编辑上限 | 5MB |
| 现有接口 | 文件树、读取、保存、新建、重命名、移动、删除、搜索、单文件资源读取 |
| 当前限制 | 未发现整库打包导出接口 |

知识库迁移最直接的方式是完整复制 `.notebooks` 目录，并在新环境调整 `NOTEBOOKS_DIR`。

## 5.3 浏览器 localStorage

| 键名 | 用途 |
| --- | --- |
| `todo_theme` | 白天/黑暗主题 |
| `todo_profile` | 昵称、头像等本地用户资料 |
| `todo_filter_state` | 工作台与日历共享的清单/收集箱筛选状态 |
| `todo_sort_mode` | 工作台清单排序方式 |
| `kb_autosave` | 知识库自动保存开关 |

这些数据只存在于当前浏览器，不随 MySQL 或文件目录迁移。清理浏览器数据或更换浏览器后需要重新设置。

---

## 6. 同一数据库中的其他模块表

实际 `self_system` 数据库还包含以下表：

- `self_system_atom`
- `self_system_atom_staging`
- `self_system_contacts`
- `self_system_contacts_photos`
- `self_system_message`
- `self_system_message_categories`
- `self_system_settings`

这些表没有被当前 Todo 后端的 `models.py` 声明，也没有由当前 Todo API 直接管理，可能属于工作区中的其他系统或历史模块。

**迁移时的区别：**

- 备份整个 `self_system` 数据库会同时包含这些其他模块的数据。
- 只想迁移 Todo 项目时，应只导出本文列出的 6 张 Todo 相关表。
- 不要在共享库中随意删除或覆盖这些表。

---

## 7. 现有导入导出能力评估

| 数据类型 | 当前读取/导出方式 | 当前导入方式 | 完整备份是否足够 |
| --- | --- | --- | --- |
| 任务、子任务、检查单 | 任务 JSON API、SQL 导出 | 创建/更新 API；无批量文件导入 | SQL 可以，普通分页 API 不建议作为完整备份 |
| 清单 | 清单 JSON API、SQL 导出 | 创建/更新 API | SQL 可以 |
| 任务标签 | 任务标签 API、SQL 导出 | 添加标签 API | SQL 可以 |
| 周期计划与总结 | 周期笔记 JSON API、SQL 导出 | 保存笔记 API | SQL 可以 |
| 自由便签 | 便签 JSON API、SQL 导出 | 新建/更新便签 API | SQL 可以 |
| 附件 | 附件元数据 API、文件系统复制 | 单文件上传 API | 必须同时复制附件目录 |
| 知识库 | 单文件读取 API、文件系统复制 | 新建/保存文件 API | 推荐直接复制整个目录 |
| 浏览器个人设置 | 浏览器 localStorage | 手工重新设置 | 不包含在数据库备份中 |
| CSV/Excel | 未发现通用导出功能 | 未发现通用导入功能 | 不适用 |
| 一键整包备份 | 未发现 | 未发现 | 不适用 |

### 为什么普通 JSON API 不能替代完整备份

- 任务列表接口有分页和单页数量上限。
- 默认通常排除归档任务、检查单模板等非普通任务。
- 附件文件本体、知识库文件和浏览器设置不在任务 JSON 中。
- 通过创建 API 重新导入时，自增 ID、父子任务关系、模板关系及附件关联可能需要额外映射。

因此，**完整迁移优先使用 SQL 备份，而不是逐页调用 API 后重新创建数据。**

---

## 8. 推荐的备份与迁移方式

### 8.1 仅备份 Todo 项目的 6 张表

以下命令使用 `--result-file`，可避免 PowerShell 重定向导致 SQL 文件编码异常：

```bash
mysqldump -h localhost -P 3306 -u root -p --single-transaction --default-character-set=utf8mb4 --result-file=todo_backup.sql self_system self_system_todo_lists self_system_todo self_system_todo_tags self_system_todo_attachments self_system_todo_notes self_system_notes
```

### 8.2 同时复制文件目录

至少保留：

```text
Self-system-todo/backend/uploads/
Self-system/.notebooks/
```

建议让数据库备份和文件复制处于同一个备份时间点。如果备份期间仍在使用系统，可能出现数据库记录与新增/删除文件不完全一致的情况；重要备份时可暂时停止写入。

### 8.3 恢复到新环境

1. 安装并启动 MySQL，创建目标数据库。
2. 导入 `todo_backup.sql`。
3. 将附件复制到新环境的 `backend/uploads/`。
4. 将知识库复制到新环境的 `.notebooks/`。
5. 修改 `backend/.env` 中的数据库连接和目录配置。
6. 启动后端，让 `create_all` 与 `ensure_schema` 检查结构。
7. 核对任务、清单、便签、周期笔记数量，并抽查子任务、标签和附件。
8. 在浏览器中重新设置主题、昵称、筛选和排序偏好。

在 CMD 中恢复示例：

```bash
mysql -h localhost -P 3306 -u root -p --default-character-set=utf8mb4 目标数据库名 < todo_backup.sql
```

PowerShell 不直接使用上述 `<` 输入重定向时，可通过 CMD 执行：

```powershell
cmd /c "mysql -h localhost -P 3306 -u root -p --default-character-set=utf8mb4 目标数据库名 < todo_backup.sql"
```

### 8.4 恢复风险提醒

- `mysqldump` 默认生成的 SQL 可能包含删除并重建同名表的语句，恢复到已有数据库会覆盖同名表。
- 建议先恢复到测试数据库验证，再切换正式配置。
- 不要只恢复任务表而遗漏清单、标签、附件、便签和周期笔记。
- 不要只复制附件目录而遗漏附件元数据表。
- 保留原始任务 ID、清单 ID、父任务 ID 和模板 ID，避免关系断裂。
- 当前部分旧表字段仍使用 `utf8/utf8_unicode_ci` 排序规则；导出导入时应显式指定连接字符集。若未来需要完整支持 emoji，可另行评估向 `utf8mb4` 的转换。

---

## 9. 后续如需“一键导入导出”，建议的最小能力

1. **导出整包**：SQL 或结构化 JSON 数据 + `uploads` + `.notebooks` + 清单/ID 映射清单，统一打成 ZIP。
2. **导入预检**：检查版本、字段、重复 ID、缺失文件和目标库已有数据，先显示影响范围。
3. **两种导入模式**：恢复到空库、合并到现有库；合并模式必须重新分配 ID 并维护父子关系。
4. **轻量业务导出**：任务、清单、便签分别支持 JSON/CSV，满足分析和跨工具交换。
5. **备份记录**：包含应用版本、导出时间、表版本、文件目录清单和校验值。

这部分是后续功能建议，当前代码尚未实现。

---

## 10. 主要代码依据

| 文件 | 内容 |
| --- | --- |
| `backend/config.py` | 数据库、附件目录和知识库目录配置 |
| `backend/database.py` | SQLAlchemy 连接、建表、补字段和索引逻辑 |
| `backend/models.py` | 6 张本项目数据表的模型、字段与枚举定义 |
| `backend/crud.py` | 查询、筛选、统计、重复任务和数据维护逻辑 |
| `backend/main.py` | 任务、清单、标签、附件、便签和周期笔记 API |
| `backend/kb.py` | 知识库文件树、读写、搜索和资源访问 API |
| `frontend/src/utils/settings.js` | 主题和用户资料 localStorage |
| `frontend/src/utils/filter.js` | 全局筛选 localStorage |
