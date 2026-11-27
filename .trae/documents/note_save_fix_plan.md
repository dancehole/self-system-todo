# 便签长文本保存失败修复与离线缓存、自动删除空便签 实施计划

## 仓库调研
- **根因**：`self_system_notes.content` 是 MySQL TEXT 类型（上限 65535 字节）。用户粘贴的长文本超过该上限时 MySQL 抛出 DataError，`update_note` 没捕获，就变成 500。`database.py` 的 `ensure_schema` 里把 content 写死为 TEXT，新建库和旧库补字段都用 TEXT。
- **前端丢内容根因**：`StickyNotes.vue.closeEditor()` 直接把 `current.value = null`，编辑时没有本地缓存，保存失败后切页即丢。
- **无空便签清理**：`createNote()` 总是立刻 POST 一条空 content 的便签；列表加载时也不会批量清理历史空便签。

## 涉及文件
- `backend/models.py`：Note.content 从 `Column(Text)` 升级为 MEDIUMTEXT。
- `backend/database.py`：ensure_schema 里把 `self_system_notes.content` 的升级路径加进去（已存在的 TEXT 列也 ALTER 成 MEDIUMTEXT）。
- `backend/crud.py`：update_note/create_note 捕获数据库异常，返回结构化错误；新增 `purge_empty_notes()`。
- `backend/main.py`：PUT /notes/{id}、POST /notes/ 捕获 422 响应；新增 GET /notes/empty_count 和 DELETE /notes/empty。
- `frontend/src/views/StickyNotes.vue`：
  1. 新增 localStorage 草稿保存（key 格式 `sticky_draft_<noteId>` 和 `sticky_draft_new`），每次内容变化都写本地，700ms 防抖。
  2. 保存失败时标记草稿为 `pending`，页面恢复、路由切回、网络恢复时自动重试。
  3. 新建便签改为**先写本地草稿，首次有内容时才 POST create**；切换编辑器前 flushSave 并保留草稿。
  4. 列表 reload 时同步调用空便签清理接口；保存时若 `content.trim() === ''` 自动走 delete。
  5. closeEditor 前 flushSave + 保留草稿，切换页签回来能恢复。
- `frontend/src/utils/api.js`：stickyNoteApi 新增 createLocalDraft / savePending / removeEmpty 等辅助方法（尽量在组件内处理，api 层只加 `updateSafe` / `createSafe` 重试辅助）。

## 实现步骤
1. 后端：models.py 改 MEDIUMTEXT；database.py ensure_schema 加 ALTER COLUMN；重启后端让迁移生效。
2. 后端：crud.py create_note/update_note 捕获 SQLAlchemyError；新增 purge_empty_notes。
3. 后端：main.py 改路由异常处理 + 新增两个空便签接口。
4. 前端：StickyNotes.vue 引入草稿存储逻辑 + 离线重试 + 空便签创建/更新清理。
5. 后端重启、前端编译检查、实际浏览器粘贴超长文本、切页返回验证内容仍在、创建空便签后自动删除。

## 依赖与注意
- MySQL MEDIUMTEXT 上限 16MB，基本够用，且兼容 utf8mb4（TEXT 才容易在 emoji/多字节字符上提前撞上 65535 字节）。
- localStorage 单条上限 5MB，长文本草稿若超过需再评估 IndexedDB，但便签内容一般在这个数量级内，先用 localStorage。
- 离线保存后在线时可能与服务端冲突（另一个浏览器改过同一条），这次先保守处理：以本地优先，提示用户手动检查。
- 空便签定义：`content` 空白字符串或 null，且 tags 为空、未置顶。

## 验证
- `Invoke-WebRequest http://localhost:8011/api/todo/notes/21` 先拿到现有便签；再 PUT 一段 80KB+ 文本 → 200。
- 前端打开便签粘贴超长文本，保存状态变“已自动保存”，刷新页面或切到其他页面再回来，内容仍在。
- 新建便签直接输入 → 保存；新建便签什么都不写就关掉 → 不创建；历史空便签自动删除。

## 风险与处理
- 旧库 ALTER COLUMN 在数据量大时会锁表；本次用户数据量小，风险低；后续若量大再走 pt-online-schema-change。
- localStorage 被用户清空 → 草稿也丢，可在 UI 上加“已缓存到本地”提示并在崩溃后自动回填时弹一个轻量提醒。
- 多个标签页同时编辑同一条便签 → 最后 flush 的覆盖，暂不做冲突检测。
