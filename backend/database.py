from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基类
Base = declarative_base()

# 已有表的增量字段（新表由 create_all 负责创建）
_TASK_COLUMN_MIGRATIONS = {
    "list_id": "INT NULL",
    "sort_order": "INT DEFAULT 0",
    "is_archived": "BOOLEAN DEFAULT 0",
    "archived_at": "DATETIME NULL",
    "is_template": "BOOLEAN DEFAULT 0",
    "template_id": "INT NULL",
    "time_end": "DATETIME NULL",
    "reminder_offset": "INT NULL",
    "reminder_at": "DATETIME NULL",
    "repeat_freq": "VARCHAR(20) NULL",
    "repeat_end_type": "VARCHAR(10) NULL",
    "repeat_until": "DATETIME NULL",
    "repeat_count": "INT NULL",
    "repeat_done_count": "INT DEFAULT 0",
    "duration": "INT DEFAULT 0",
    "timer_started_at": "DATETIME NULL",
}

_LIST_COLUMN_MIGRATIONS = {
    "show_on_calendar": "BOOLEAN DEFAULT 1",
    "list_type": "VARCHAR(10) DEFAULT 'todo'",
}

# 任务列表/搜索高频过滤字段索引，数据量大时显著降低扫描成本
_TASK_INDEXES = {
    "ix_todo_list_filter": "(is_archived, is_template, parent_id)",
    "ix_todo_planned_time": "(planned_time)",
    "ix_todo_created_at": "(created_at)",
    "ix_todo_status": "(status)",
    "ix_todo_list_id": "(list_id)",
}

def ensure_schema():
    """为已存在的表补齐新增字段，避免丢失历史数据。"""
    inspector = inspect(engine)

    # 迁移 self_system_todo
    if "self_system_todo" in inspector.get_table_names():
        existing = {col["name"] for col in inspector.get_columns("self_system_todo")}
        with engine.begin() as conn:
            for column, ddl in _TASK_COLUMN_MIGRATIONS.items():
                if column not in existing:
                    conn.execute(text(f"ALTER TABLE self_system_todo ADD COLUMN {column} {ddl}"))

        # 任务状态枚举新增「顺延」（SQLAlchemy Enum 存的是枚举名）
        status_col = next((c for c in inspector.get_columns("self_system_todo") if c["name"] == "status"), None)
        if status_col is not None and "POSTPONED" not in str(status_col["type"]):
            with engine.begin() as conn:
                conn.execute(text(
                    "ALTER TABLE self_system_todo MODIFY COLUMN status "
                    "ENUM('NOT_STARTED','PLANNING','IN_PROGRESS','PARTIAL_COMPLETED',"
                    "'COMPLETED','ABANDONED','SUSPENDED','POSTPONED') NULL"
                ))

        # 补齐查询索引（仅创建缺失项）
        existing_indexes = {idx["name"] for idx in inspector.get_indexes("self_system_todo")}
        with engine.begin() as conn:
            for name, columns in _TASK_INDEXES.items():
                if name not in existing_indexes:
                    conn.execute(text(
                        f"CREATE INDEX {name} ON self_system_todo {columns}"
                    ))

        # content / progress_description / completion_log 统一补 utf8mb4 字符集（TEXT 64KB 足够日常使用）
        col_infos = inspector.get_columns("self_system_todo")
        cols = {col["name"]: col for col in col_infos}
        for col_name in ("content", "progress_description", "completion_log"):
            col = cols.get(col_name)
            if col is None:
                continue
            col_collate = str(col.get("collation") or "").upper()
            if "UTF8MB4" not in col_collate:
                with engine.begin() as conn:
                    conn.execute(text(
                        f"ALTER TABLE self_system_todo MODIFY COLUMN {col_name} "
                        "TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL"
                    ))

    # 迁移 self_system_todo_lists
    if "self_system_todo_lists" in inspector.get_table_names():
        existing = {col["name"] for col in inspector.get_columns("self_system_todo_lists")}
        with engine.begin() as conn:
            for column, ddl in _LIST_COLUMN_MIGRATIONS.items():
                if column not in existing:
                    conn.execute(text(f"ALTER TABLE self_system_todo_lists ADD COLUMN {column} {ddl}"))

    # === 便签模型变更：旧三表 → 单表 self_system_todo_notes ===
    insp = inspect(engine)
    existing_tables = insp.get_table_names()
    old_tables_present = [t for t in (
        "self_system_sticky_note_tags",
        "self_system_sticky_notes",
        "self_system_note_groups",
    ) if t in existing_tables]

    if old_tables_present:
        with engine.begin() as conn:
            # 先把旧便签数据搬到新表（若新表不存在）
            if "self_system_todo_notes" not in existing_tables and "self_system_sticky_notes" in existing_tables:
                conn.execute(text("""
                    CREATE TABLE self_system_todo_notes (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        content TEXT NULL,
                        pinned BOOLEAN DEFAULT 0,
                        tags JSON NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                    )
                """))
                # 旧标题并入正文首段
                conn.execute(text("""
                    INSERT INTO self_system_todo_notes
                    (content, pinned, tags, created_at, updated_at)
                    SELECT
                        CONCAT_WS('\n\n', NULLIF(TRIM(sn.title), ''), NULLIF(sn.content, '')),
                        sn.pinned, '[]',
                        sn.created_at, sn.updated_at
                    FROM self_system_sticky_notes sn
                """))
            # 清旧表
            for old_table in old_tables_present:
                conn.execute(text(f"DROP TABLE IF EXISTS {old_table}"))

    # === 便签精简：标题并入正文，去掉分组/颜色字段 ===
    insp = inspect(engine)
    if "self_system_todo_notes" in insp.get_table_names():
        note_col_infos = insp.get_columns("self_system_todo_notes")
        note_cols = {col["name"]: col for col in note_col_infos}
        with engine.begin() as conn:
            for column, ddl in {
                "content": "MEDIUMTEXT NULL",
                "pinned": "BOOLEAN DEFAULT 0",
                "tags": "JSON NULL",
            }.items():
                col = note_cols.get(column)
                if col is None:
                    conn.execute(text(f"ALTER TABLE self_system_todo_notes ADD COLUMN {column} {ddl}"))
                elif column == "content":
                    col_type = str(col["type"]).upper()
                    col_collate = str(col.get("collation") or "").upper()
                    need_medium = "MEDIUMTEXT" not in col_type and "LONGTEXT" not in col_type
                    need_utf8mb4 = "UTF8MB4" not in col_collate
                    if need_medium or need_utf8mb4:
                        conn.execute(text(
                            "ALTER TABLE self_system_todo_notes MODIFY COLUMN content "
                            "MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL"
                        ))
            if "title" in note_cols:
                conn.execute(text("""
                    UPDATE self_system_todo_notes
                    SET content = CONCAT_WS('\n\n', NULLIF(TRIM(title), ''), NULLIF(content, ''))
                    WHERE title IS NOT NULL AND TRIM(title) <> ''
                """))
            for legacy in ("title", "group_name", "color"):
                if legacy in note_cols:
                    conn.execute(text(f"ALTER TABLE self_system_todo_notes DROP COLUMN {legacy}"))

# 获取数据库会话的依赖函数
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()