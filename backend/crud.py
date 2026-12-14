from sqlalchemy.orm import Session, selectinload
from sqlalchemy import and_, or_, func, case, text
from sqlalchemy.exc import SQLAlchemyError, DataError
from datetime import datetime, timedelta, time
from typing import List, Optional
import calendar
import models
import schemas

_REPEAT_FREQS = {"daily", "weekly", "monthly", "yearly"}


def _add_months(value: datetime, months: int) -> datetime:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def _advance_by_freq(value: datetime, freq: str) -> datetime:
    """按重复频率推进一次时间。"""
    if freq == "daily":
        return value + timedelta(days=1)
    if freq == "weekly":
        return value + timedelta(weeks=1)
    if freq == "monthly":
        return _add_months(value, 1)
    if freq == "yearly":
        return _add_months(value, 12)
    return value


def _sync_reminder(task: models.TodoTask) -> None:
    """按提前分钟数重算提醒时间；自定义提醒（无提前量）保持不变。"""
    if task.reminder_offset is not None and task.planned_time:
        task.reminder_at = task.planned_time - timedelta(minutes=task.reminder_offset)


def _advance_repeat(task: models.TodoTask) -> bool:
    """
    重复任务完成时推进到下一次；返回是否已推进（False 表示重复已结束）。
    采用"冰释前嫌"策略：无论逾期多久，直接跳到从今天起的下一个周期点。
    """
    freq = task.repeat_freq
    if freq not in _REPEAT_FREQS:
        return False

    now = datetime.now()
    old = task.planned_time or now

    # 从"今天"开始找下一个周期点：保留原任务的 hour:minute，日期必须严格 > 今天
    candidate = now.replace(
        hour=old.hour, minute=old.minute,
        second=0, microsecond=0
    )
    if candidate.date() <= now.date():
        candidate = _advance_by_freq(candidate, freq)
    next_time = candidate

    done_count = (task.repeat_done_count or 0) + 1

    # 结束条件判断
    if task.repeat_end_type == "count" and task.repeat_count:
        if done_count >= task.repeat_count:
            return False
    elif task.repeat_end_type == "until" and task.repeat_until:
        until = task.repeat_until
        if isinstance(until, datetime):
            until = until.replace(hour=23, minute=59, second=59, microsecond=0)
        if next_time > until:
            return False

    if task.time_end:
        # time_end 也用同样策略跳到今天之后
        old_end = task.time_end
        end_candidate = now.replace(
            hour=old_end.hour, minute=old_end.minute,
            second=0, microsecond=0
        )
        if end_candidate.date() <= now.date():
            end_candidate = _advance_by_freq(end_candidate, freq)
        task.time_end = end_candidate
    task.planned_time = next_time
    task.repeat_done_count = done_count
    task.reminder_at = None
    _sync_reminder(task)
    return True

def _record_list_ids(db: Session) -> List[int]:
    """所有"只记录"清单的 ID。"""
    return [
        row[0] for row in db.query(models.TodoList.id).filter(
            models.TodoList.list_type == "record"
        ).all()
    ]

def _exclude_record_lists(db: Session, filters: list, list_ids: Optional[List[int]] = None):
    """把"只记录"清单的任务排除在待办查询之外（收集箱不受影响）。"""
    record_ids = _record_list_ids(db)
    if not record_ids:
        return filters
    cond = or_(
        models.TodoTask.list_id.is_(None),
        models.TodoTask.list_id.notin_(record_ids)
    )
    if list_ids is not None:
        cond = and_(cond, models.TodoTask.list_id.in_(list_ids))
    filters.append(cond)
    return filters

# 创建任务
def create_task(db: Session, task: schemas.TaskCreate) -> models.TodoTask:
    task_data = task.model_dump(exclude={"tags"})
    db_task = models.TodoTask(**task_data)

    # 处理计划时间：记录清单自动带日期；待办清单默认不排期
    if task_data.get("planned_time") is None:
        target_list = None
        if task_data.get("list_id") is not None:
            target_list = db.query(models.TodoList).filter(
                models.TodoList.id == task_data["list_id"]
            ).first()
        if target_list and target_list.list_type == "record":
            db_task.planned_time = datetime.now()

    _sync_reminder(db_task)

    db.add(db_task)
    db.commit()
    db.refresh(db_task)

    # 添加标签
    for tag in task.tags or []:
        db_tag = models.TodoTag(
            task_id=db_task.id,
            tag_name=tag.tag_name,
            tag_color=tag.tag_color
        )
        db.add(db_tag)

    db.commit()
    db.refresh(db_task)
    return db_task

# 获取单个任务
def get_task(db: Session, task_id: int) -> Optional[models.TodoTask]:
    return db.query(models.TodoTask).filter(models.TodoTask.id == task_id).first()

# 获取任务列表
def get_tasks(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: Optional[schemas.TaskStatus] = None,
    priority: Optional[schemas.PriorityLevel] = None,
    parent_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    keyword: Optional[str] = None,
    is_archived: Optional[bool] = False,
    list_id: Optional[int] = None,
    inbox: bool = False,
    unscheduled: bool = False,
    only_parent: bool = False,
    include_templates: bool = False,
    parent_ids: Optional[List[int]] = None,
    sort_by: str = "planned_time",
    order: str = "asc"
) -> tuple:
    query = db.query(models.TodoTask)

    # 检查单模板及其条目默认不进入普通任务列表
    if not include_templates:
        query = query.filter(models.TodoTask.is_template == False)

    # 筛选条件
    if status:
        query = query.filter(models.TodoTask.status == status)
    if priority:
        query = query.filter(models.TodoTask.priority == priority)
    if parent_id is not None:
        query = query.filter(models.TodoTask.parent_id == parent_id)
    if parent_ids:
        query = query.filter(models.TodoTask.parent_id.in_(parent_ids))
    if only_parent:
        query = query.filter(models.TodoTask.parent_id.is_(None))
    if is_archived is not None:
        query = query.filter(models.TodoTask.is_archived == is_archived)
    if inbox:
        query = query.filter(models.TodoTask.list_id.is_(None))
    elif list_id is not None:
        query = query.filter(models.TodoTask.list_id == list_id)
    if unscheduled:
        query = query.filter(models.TodoTask.planned_time.is_(None))

    # 排除"只记录"清单的任务（收集箱/显式指定 list_id 时不受影响）
    if not inbox and not unscheduled and list_id is None:
        record_ids = _record_list_ids(db)
        if record_ids:
            query = query.filter(
                or_(
                    models.TodoTask.list_id.is_(None),
                    models.TodoTask.list_id.notin_(record_ids)
                )
            )
    if keyword:
        # 转义 LIKE 通配符，避免用户输入 % _ 触发全表匹配
        escaped = keyword.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        if escaped:
            query = query.filter(
                or_(
                    models.TodoTask.title.like(f"%{escaped}%"),
                    models.TodoTask.content.like(f"%{escaped}%")
                )
            )
    if start_date:
        query = query.filter(models.TodoTask.planned_time >= start_date)
    if end_date:
        query = query.filter(models.TodoTask.planned_time <= end_date)

    # 统计总数
    total = query.count()

    # 排序
    order_by = _resolve_order(sort_by, order)
    # 预加载标签/附件，避免序列化时逐条查询（N+1）
    tasks = (
        query.options(
            selectinload(models.TodoTask.tags),
            selectinload(models.TodoTask.attachments),
        )
        .order_by(*order_by)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return total, tasks

def _resolve_order(sort_by: str, order: str):
    desc = order == "desc"
    if sort_by == "default":
        # 默认排序：按手动排序值，其次按创建顺序
        return [models.TodoTask.sort_order.asc(), models.TodoTask.id.asc()]
    priority_rank = case(
        (models.TodoTask.priority == schemas.PriorityLevel.P0, 0),
        (models.TodoTask.priority == schemas.PriorityLevel.P1, 1),
        (models.TodoTask.priority == schemas.PriorityLevel.P2, 2),
        else_=3
    )
    mapping = {
        "planned_time": models.TodoTask.planned_time,
        "created_at": models.TodoTask.created_at,
        "updated_at": models.TodoTask.updated_at,
        "end_time": models.TodoTask.end_time,
        "priority": priority_rank,
        "title": models.TodoTask.title,
        "sort_order": models.TodoTask.sort_order,
    }
    column = mapping.get(sort_by, models.TodoTask.planned_time)
    main = column.desc() if desc else column.asc()
    # 同优先级下按创建时间倒序，保证列表稳定
    return [main, models.TodoTask.id.desc()]

# 获取今日任务
def get_today_tasks(db: Session, day: Optional[datetime] = None) -> List[models.TodoTask]:
    base = day or datetime.now()
    start = datetime.combine(base.date(), time.min)
    end = start + timedelta(days=1)

    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.planned_time >= start,
            models.TodoTask.planned_time < end,
            models.TodoTask.is_archived == False,
            models.TodoTask.is_template == False
        )
    ).order_by(models.TodoTask.planned_time.asc()).all()

# 获取本周任务
def get_week_tasks(db: Session, day: Optional[datetime] = None) -> List[models.TodoTask]:
    base = day or datetime.now()
    start_of_week = base.date() - timedelta(days=base.date().weekday())
    start = datetime.combine(start_of_week, time.min)
    end = start + timedelta(days=7)

    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.planned_time >= start,
            models.TodoTask.planned_time < end,
            models.TodoTask.is_archived == False,
            models.TodoTask.is_template == False
        )
    ).order_by(models.TodoTask.planned_time.asc()).all()

# 获取本月任务
def get_month_tasks(db: Session, day: Optional[datetime] = None) -> List[models.TodoTask]:
    base = day or datetime.now()
    start_of_month = base.date().replace(day=1)
    if base.month == 12:
        next_month = base.date().replace(year=base.year + 1, month=1, day=1)
    else:
        next_month = base.date().replace(month=base.month + 1, day=1)

    start = datetime.combine(start_of_month, time.min)
    end = datetime.combine(next_month, time.min)

    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.planned_time >= start,
            models.TodoTask.planned_time < end,
            models.TodoTask.is_archived == False,
            models.TodoTask.is_template == False
        )
    ).order_by(models.TodoTask.planned_time.asc()).all()

# 年度统计：12 个月的任务总量与完成量（含归档，保留历史统计）
def get_year_stats(db: Session, year: int, list_ids: Optional[List[int]] = None) -> list:
    start = datetime(year, 1, 1)
    end = datetime(year + 1, 1, 1)
    filters = [
        models.TodoTask.planned_time >= start,
        models.TodoTask.planned_time < end,
        models.TodoTask.is_template == False,
    ]
    _exclude_record_lists(db, filters)
    if list_ids is not None:
        filters.append(models.TodoTask.list_id.in_(list_ids))
    rows = (
        db.query(
            func.month(models.TodoTask.planned_time).label("m"),
            func.count(models.TodoTask.id).label("total"),
            func.sum(case(
                (models.TodoTask.status == schemas.TaskStatus.COMPLETED, 1), else_=0
            )).label("completed"),
        )
        .filter(and_(*filters))
        .group_by(func.month(models.TodoTask.planned_time))
        .all()
    )
    by_month = {
        int(r.m): {"total": int(r.total), "completed": int(r.completed or 0)}
        for r in rows
    }
    return [
        {
            "month": m,
            "total": by_month.get(m, {}).get("total", 0),
            "completed": by_month.get(m, {}).get("completed", 0),
        }
        for m in range(1, 13)
    ]

# ==================== 计划/总结笔记 ====================

_NOTE_SCOPES = {"year", "month", "week"}
_NOTE_KINDS = {"note"}

def get_periodic_notes(db: Session, scope: str, period: str) -> List[models.TodoNote]:
    return db.query(models.TodoNote).filter(
        and_(models.TodoNote.scope == scope, models.TodoNote.period == period)
    ).all()

def upsert_periodic_note(db: Session, scope: str, period: str, kind: str, content: str) -> models.TodoNote:
    note = db.query(models.TodoNote).filter(
        and_(
            models.TodoNote.scope == scope,
            models.TodoNote.period == period,
            models.TodoNote.kind == kind,
        )
    ).first()

    if note:
        note.content = content
    else:
        note = models.TodoNote(scope=scope, period=period, kind=kind, content=content)
        db.add(note)

    db.commit()
    db.refresh(note)
    return note

# 年度十二宫格：某年 12 个月的「计划与总结」（统一 kind=note）
def get_month_overview(db: Session, year: int) -> List[dict]:
    notes = db.query(models.TodoNote).filter(
        and_(
            models.TodoNote.scope == "month",
            models.TodoNote.kind == "note",
            models.TodoNote.period.like(f"{year}-%"),
        )
    ).all()

    lookup = {n.period: n.content for n in notes}
    result = []
    for m in range(1, 13):
        period = f"{year}-{m:02d}"
        result.append({
            "period": period,
            "content": lookup.get(period),
        })
    return result

# 获取任意日期范围内的任务（周/月视图使用）
def get_tasks_range(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    archived: bool = False,
    only_parent: bool = False,
    list_ids: Optional[List[int]] = None,
    include_inbox: bool = True,
    calendar_only: bool = False
) -> List[models.TodoTask]:
    query = db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.planned_time >= start_date,
            models.TodoTask.planned_time < end_date,
            models.TodoTask.is_archived == archived,
            models.TodoTask.is_template == False
        )
    )
    if only_parent:
        query = query.filter(models.TodoTask.parent_id.is_(None))

    # 日历视图：如果没有手动选清单，自动过滤 show_on_calendar=true 的清单
    if calendar_only and list_ids is None:
        calendar_list_ids = [l.id for l in db.query(models.TodoList).filter(
            models.TodoList.show_on_calendar == True
        ).all()]
        query = query.filter(or_(
            models.TodoTask.list_id.in_(calendar_list_ids),
            models.TodoTask.list_id.is_(None) if include_inbox else models.TodoTask.list_id.in_([])
        ))
    elif list_ids is not None:
        if include_inbox:
            # 多选清单时，同时收集箱任务也显示
            query = query.filter(or_(
                models.TodoTask.list_id.in_(list_ids),
                models.TodoTask.list_id.is_(None)
            ))
        else:
            query = query.filter(models.TodoTask.list_id.in_(list_ids))
    return query.order_by(models.TodoTask.planned_time.asc()).all()

# 获取任务树（包含子任务）
def get_task_tree(db: Session, task_id: int) -> Optional[models.TodoTask]:
    task = get_task(db, task_id)
    if not task:
        return None

    def load_children(parent_task):
        children = db.query(models.TodoTask).filter(
            models.TodoTask.parent_id == parent_task.id
        ).all()
        for child in children:
            load_children(child)

    load_children(task)
    return task

# 获取根任务（无父任务的任务）
def get_root_tasks(db: Session) -> List[models.TodoTask]:
    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.parent_id.is_(None),
            models.TodoTask.is_archived == False,
            models.TodoTask.is_template == False
        )
    ).order_by(models.TodoTask.planned_time.desc()).all()

# 更新任务
def update_task(db: Session, task_id: int, task_update: schemas.TaskUpdate) -> Optional[models.TodoTask]:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    update_data = task_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_task, field, value)

    # 计划时间或提醒提前量变化时重算提醒时间
    if "planned_time" in update_data or "reminder_offset" in update_data:
        if db_task.reminder_offset is not None:
            _sync_reminder(db_task)

    # 状态改为已完成时自动记录完成时间，改回未完成时清空
    if "status" in update_data and "end_time" not in update_data:
        if update_data["status"] == schemas.TaskStatus.COMPLETED:
            # 重复任务：不标记完成，推进到下一次
            if db_task.repeat_freq and _advance_repeat(db_task):
                db_task.status = schemas.TaskStatus.NOT_STARTED
                db_task.end_time = None
            else:
                db_task.end_time = datetime.now()
                if not db_task.start_time:
                    db_task.start_time = db_task.created_at
        else:
            db_task.end_time = None

    db.commit()
    db.refresh(db_task)
    return db_task

# 删除任务
def delete_task(db: Session, task_id: int) -> bool:
    db_task = get_task(db, task_id)
    if not db_task:
        return False

    db.delete(db_task)
    db.commit()
    return True

# 切换完成状态
def set_task_completed(db: Session, task_id: int, completed: bool) -> Optional[models.TodoTask]:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    if completed:
        # 重复任务：不标记完成，推进到下一次
        if db_task.repeat_freq and _advance_repeat(db_task):
            db_task.status = schemas.TaskStatus.NOT_STARTED
            db_task.end_time = None
        else:
            db_task.status = schemas.TaskStatus.COMPLETED
            db_task.end_time = datetime.now()
            if not db_task.start_time:
                db_task.start_time = db_task.created_at
    else:
        db_task.status = schemas.TaskStatus.NOT_STARTED
        db_task.end_time = None

    db.commit()
    db.refresh(db_task)
    return db_task

# 归档 / 恢复
def set_task_archived(db: Session, task_id: int, archived: bool) -> Optional[models.TodoTask]:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    db_task.is_archived = archived
    db_task.archived_at = datetime.now() if archived else None

    # 父任务归档/恢复时同步处理子任务
    children = db.query(models.TodoTask).filter(
        models.TodoTask.parent_id == task_id
    ).all()
    for child in children:
        child.is_archived = archived
        child.archived_at = datetime.now() if archived else None

    db.commit()
    db.refresh(db_task)
    return db_task

# 获取工作台数据（某一天）
def get_workbench(db: Session, day: datetime, list_ids: Optional[List[int]] = None) -> dict:
    start = datetime.combine(day.date(), time.min)
    end = start + timedelta(days=1)

    day_filters = [
        models.TodoTask.planned_time >= start,
        models.TodoTask.planned_time < end,
        models.TodoTask.is_archived == False,
        models.TodoTask.parent_id.is_(None),
        models.TodoTask.is_template == False
    ]
    if list_ids is not None:
        day_filters.append(models.TodoTask.list_id.in_(list_ids))
    _exclude_record_lists(db, day_filters)

    day_tasks = db.query(models.TodoTask).filter(and_(*day_filters)).all()

    overdue_filters = [
        models.TodoTask.planned_time < start,
        models.TodoTask.planned_time.isnot(None),
        models.TodoTask.is_archived == False,
        models.TodoTask.parent_id.is_(None),
        models.TodoTask.status != schemas.TaskStatus.COMPLETED,
        models.TodoTask.status != schemas.TaskStatus.ABANDONED,
        models.TodoTask.status != schemas.TaskStatus.SUSPENDED,
        models.TodoTask.status != schemas.TaskStatus.PARTIAL_COMPLETED,
        models.TodoTask.is_template == False
    ]
    if list_ids is not None:
        overdue_filters.append(models.TodoTask.list_id.in_(list_ids))
    _exclude_record_lists(db, overdue_filters)

    overdue = db.query(models.TodoTask).filter(
        and_(*overdue_filters)
    ).order_by(models.TodoTask.planned_time.asc()).limit(50).all()

    def sort_key(t):
        return (
            0 if t.status != schemas.TaskStatus.COMPLETED else 1,
            {"P0": 0, "P1": 1, "P2": 2, "P3": 3}.get(
                t.priority.value if hasattr(t.priority, "value") else str(t.priority), 2
            ),
            t.planned_time or datetime.min
        )

    day_tasks.sort(key=sort_key)
    completed = [t for t in day_tasks if t.status == schemas.TaskStatus.COMPLETED]

    # 挂起任务：完成部分挂起 + 已挂起停滞，不限制 planned_time 是否过期
    suspended_filters = [
        models.TodoTask.is_archived == False,
        models.TodoTask.parent_id.is_(None),
        models.TodoTask.status.in_([
            schemas.TaskStatus.PARTIAL_COMPLETED,
            schemas.TaskStatus.SUSPENDED,
        ]),
        models.TodoTask.is_template == False
    ]
    if list_ids is not None:
        suspended_filters.append(models.TodoTask.list_id.in_(list_ids))
    _exclude_record_lists(db, suspended_filters)
    suspended = (
        db.query(models.TodoTask)
        .filter(and_(*suspended_filters))
        .order_by(models.TodoTask.planned_time.asc())
        .limit(50)
        .all()
    )

    return {
        "date": day.date().isoformat(),
        "tasks": day_tasks,
        "overdue": overdue,
        "suspended": suspended,
        "stats": {
            "total": len(day_tasks),
            "completed": len(completed),
            "overdue": len(overdue),
            "suspended": len(suspended),
            "progress": round(len(completed) / len(day_tasks) * 100) if day_tasks else 0
        }
    }

# 获取任务统计
def get_task_stats(db: Session) -> dict:
    total = db.query(models.TodoTask).filter(models.TodoTask.is_archived == False, models.TodoTask.is_template == False).count()

    def value_of(item):
        return item.value if hasattr(item, "value") else str(item)

    status_stats = db.query(
        models.TodoTask.status,
        func.count(models.TodoTask.id)
    ).filter(models.TodoTask.is_archived == False, models.TodoTask.is_template == False).group_by(models.TodoTask.status).all()
    by_status = {value_of(status): count for status, count in status_stats}

    priority_stats = db.query(
        models.TodoTask.priority,
        func.count(models.TodoTask.id)
    ).filter(models.TodoTask.is_archived == False, models.TodoTask.is_template == False).group_by(models.TodoTask.priority).all()
    by_priority = {value_of(priority): count for priority, count in priority_stats}

    workload_stats = db.query(
        models.TodoTask.workload_type,
        func.count(models.TodoTask.id)
    ).filter(models.TodoTask.is_archived == False, models.TodoTask.is_template == False).group_by(models.TodoTask.workload_type).all()
    by_workload = {value_of(workload): count for workload, count in workload_stats}

    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)
    today_start = datetime.combine(today, time.min)

    completed_today = db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.status == schemas.TaskStatus.COMPLETED,
            models.TodoTask.end_time >= today_start,
            models.TodoTask.end_time < tomorrow
        )
    ).count()

    created_today = db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.created_at >= today_start,
            models.TodoTask.created_at < tomorrow
        )
    ).count()

    archived_count = db.query(models.TodoTask).filter(
        models.TodoTask.is_archived == True
    ).count()

    return {
        "total": total,
        "by_status": by_status,
        "by_priority": by_priority,
        "by_workload": by_workload,
        "completed_today": completed_today,
        "created_today": created_today,
        "archived": archived_count
    }

# ==================== 清单 ====================

def get_lists(db: Session, include_count: bool = True) -> List[dict]:
    lists = db.query(models.TodoList).order_by(
        models.TodoList.sort_order.asc(), models.TodoList.id.asc()
    ).all()

    if not include_count:
        return lists

    result = []
    for item in lists:
        count = db.query(func.count(models.TodoTask.id)).filter(
            and_(
                models.TodoTask.list_id == item.id,
                models.TodoTask.is_archived == False,
                models.TodoTask.is_template == False,
                models.TodoTask.status != schemas.TaskStatus.COMPLETED
            )
        ).scalar() or 0
        result.append({
            "id": item.id,
            "name": item.name,
            "color": item.color,
            "list_type": item.list_type,
            "show_on_calendar": item.show_on_calendar,
            "sort_order": item.sort_order,
            "created_at": item.created_at,
            "task_count": count
        })
    return result

def get_list(db: Session, list_id: int) -> Optional[models.TodoList]:
    return db.query(models.TodoList).filter(models.TodoList.id == list_id).first()

def create_list(db: Session, data: schemas.ListCreate) -> models.TodoList:
    db_list = models.TodoList(**data.model_dump())
    db.add(db_list)
    db.commit()
    db.refresh(db_list)
    return db_list

def update_list(db: Session, list_id: int, data: schemas.ListUpdate) -> Optional[models.TodoList]:
    db_list = get_list(db, list_id)
    if not db_list:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(db_list, field, value)
    db.commit()
    db.refresh(db_list)
    return db_list

def delete_list(db: Session, list_id: int) -> bool:
    db_list = get_list(db, list_id)
    if not db_list:
        return False
    # 清单下的任务回到收集箱
    db.query(models.TodoTask).filter(models.TodoTask.list_id == list_id).update(
        {"list_id": None}
    )
    db.delete(db_list)
    db.commit()
    return True

# ==================== 检查单（模板 -> 实例） ====================

def get_checklist(db: Session, checklist_id: int) -> Optional[models.TodoTask]:
    """获取检查单模板本体。"""
    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.id == checklist_id,
            models.TodoTask.is_template == True,
            models.TodoTask.parent_id.is_(None)
        )
    ).first()

def get_checklist_items(db: Session, checklist_id: int) -> List[models.TodoTask]:
    """获取模板下的检查项（按顺序）。"""
    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.parent_id == checklist_id,
            models.TodoTask.is_template == True
        )
    ).order_by(models.TodoTask.sort_order.asc(), models.TodoTask.id.asc()).all()

def get_checklists(db: Session) -> List[dict]:
    """获取全部检查单模板及其条目。"""
    templates = db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.is_template == True,
            models.TodoTask.parent_id.is_(None)
        )
    ).order_by(models.TodoTask.sort_order.asc(), models.TodoTask.created_at.asc()).all()
    return [{"template": t, "items": get_checklist_items(db, t.id)} for t in templates]

def create_checklist(db: Session, data: schemas.ChecklistCreate) -> models.TodoTask:
    """创建检查单模板（含初始检查项）。"""
    now = datetime.now()
    template = models.TodoTask(
        title=data.title,
        content=data.content or "",
        priority=data.priority or schemas.PriorityLevel.P2,
        list_id=data.list_id,
        planned_time=now,
        status=schemas.TaskStatus.NOT_STARTED,
        is_template=True,
        sort_order=0,
    )
    db.add(template)
    db.flush()

    for index, item in enumerate(data.items or []):
        db.add(models.TodoTask(
            title=item.title,
            content=item.content,
            parent_id=template.id,
            is_template=True,
            list_id=data.list_id,
            planned_time=now,
            sort_order=index,
            status=schemas.TaskStatus.NOT_STARTED,
        ))

    db.commit()
    db.refresh(template)
    return template

def update_checklist(db: Session, checklist_id: int, data: schemas.ChecklistUpdate) -> Optional[models.TodoTask]:
    template = get_checklist(db, checklist_id)
    if not template:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(template, field, value)
    db.commit()
    db.refresh(template)
    return template

def delete_checklist(db: Session, checklist_id: int) -> bool:
    template = get_checklist(db, checklist_id)
    if not template:
        return False
    # 先删除模板条目，再删除模板本体
    db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.parent_id == checklist_id,
            models.TodoTask.is_template == True
        )
    ).delete(synchronize_session=False)
    db.delete(template)
    db.commit()
    return True

def add_checklist_item(db: Session, checklist_id: int, data: schemas.ChecklistItemCreate) -> Optional[models.TodoTask]:
    template = get_checklist(db, checklist_id)
    if not template:
        return None
    max_order = db.query(func.max(models.TodoTask.sort_order)).filter(
        and_(
            models.TodoTask.parent_id == checklist_id,
            models.TodoTask.is_template == True
        )
    ).scalar()
    item = models.TodoTask(
        title=data.title,
        content=data.content,
        parent_id=checklist_id,
        is_template=True,
        list_id=template.list_id,
        planned_time=datetime.now(),
        sort_order=(max_order or 0) + 1,
        status=schemas.TaskStatus.NOT_STARTED,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def get_checklist_item(db: Session, item_id: int) -> Optional[models.TodoTask]:
    return db.query(models.TodoTask).filter(
        and_(
            models.TodoTask.id == item_id,
            models.TodoTask.is_template == True,
            models.TodoTask.parent_id.isnot(None)
        )
    ).first()

def update_checklist_item(db: Session, item_id: int, data: schemas.ChecklistItemUpdate) -> Optional[models.TodoTask]:
    item = get_checklist_item(db, item_id)
    if not item:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item

def delete_checklist_item(db: Session, item_id: int) -> bool:
    item = get_checklist_item(db, item_id)
    if not item:
        return False
    db.delete(item)
    db.commit()
    return True

def instantiate_checklist(
    db: Session,
    checklist_id: int,
    planned_time: datetime,
    list_id: Optional[int] = None,
    title: Optional[str] = None,
) -> Optional[models.TodoTask]:
    """把模板实例化为一条真实 todo（模板条目复制为其子任务）。"""
    template = get_checklist(db, checklist_id)
    if not template:
        return None

    target_list = list_id if list_id is not None else template.list_id
    instance = models.TodoTask(
        title=title or template.title,
        content=template.content,
        priority=template.priority,
        quadrant=template.quadrant,
        workload_type=template.workload_type,
        planned_time=planned_time,
        list_id=target_list,
        status=schemas.TaskStatus.NOT_STARTED,
        is_template=False,
        template_id=template.id,
    )
    db.add(instance)
    db.flush()

    for item in get_checklist_items(db, checklist_id):
        db.add(models.TodoTask(
            title=item.title,
            content=item.content,
            priority=item.priority,
            workload_type=item.workload_type,
            parent_id=instance.id,
            list_id=target_list,
            planned_time=planned_time,
            sort_order=item.sort_order,
            status=schemas.TaskStatus.NOT_STARTED,
        ))

    db.commit()
    db.refresh(instance)
    return instance

# 添加附件
def add_attachment(db: Session, task_id: int, filename: str, filepath: str,
                   filetype: Optional[str] = None, filesize: Optional[int] = None) -> models.TodoAttachment:
    db_attachment = models.TodoAttachment(
        task_id=task_id,
        filename=filename,
        filepath=filepath,
        filetype=filetype,
        filesize=filesize
    )
    db.add(db_attachment)
    db.commit()
    db.refresh(db_attachment)
    return db_attachment

# 删除附件
def delete_attachment(db: Session, attachment_id: int) -> bool:
    attachment = db.query(models.TodoAttachment).filter(
        models.TodoAttachment.id == attachment_id
    ).first()

    if not attachment:
        return False

    db.delete(attachment)
    db.commit()
    return True

# 添加标签
def add_tag(db: Session, task_id: int, tag_name: str, tag_color: Optional[str] = None) -> models.TodoTag:
    db_tag = models.TodoTag(
        task_id=task_id,
        tag_name=tag_name,
        tag_color=tag_color
    )
    db.add(db_tag)
    db.commit()
    db.refresh(db_tag)
    return db_tag

# 删除标签
def delete_tag(db: Session, tag_id: int) -> bool:
    tag = db.query(models.TodoTag).filter(models.TodoTag.id == tag_id).first()

    if not tag:
        return False

    db.delete(tag)
    db.commit()
    return True

# ==================== 自由便签 ====================
# 单表 models.Note（正文即内容，标题由首段推导，无分组）

def note_title(content: Optional[str], fallback: str = "") -> str:
    """取正文首段（到空行为止）作为标题，去掉常见 Markdown 标记。"""
    text = (content or "").strip()
    if not text:
        return fallback
    first = text.split("\n\n", 1)[0].strip()
    # 去掉行首 markdown 标记与行内强调/代码符号
    lines = []
    for line in first.splitlines():
        line = line.strip()
        if not line:
            continue
        line = line.lstrip("#>").strip()
        line = line.lstrip("-•*").strip()
        lines.append(line)
    title = " ".join(lines)
    title = title.replace("**", "").replace("`", "").replace("*", "")
    return (title or fallback)[:200]

def _note_to_dict(note) -> dict:
    return {
        "id": note.id,
        "content": note.content,
        "pinned": note.pinned,
        "tags": note.tags or [],
        "created_at": note.created_at,
        "updated_at": note.updated_at,
    }

def list_notes(
    db: Session,
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 500,
) -> tuple:
    query = db.query(models.Note)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(models.Note.content.ilike(like))
    total = query.count()
    notes = query.order_by(
        models.Note.pinned.desc(),
        models.Note.updated_at.desc(),
        models.Note.id.desc(),
    ).offset((page - 1) * page_size).limit(page_size).all()
    return total, [_note_to_dict(n) for n in notes]

def get_note(db: Session, note_id: int) -> Optional[dict]:
    n = db.query(models.Note).filter(models.Note.id == note_id).first()
    return _note_to_dict(n) if n else None

def create_note(db: Session, data: schemas.NoteCreate) -> dict:
    payload = data.model_dump()
    n = models.Note(**payload)
    try:
        db.add(n)
        db.commit()
        db.refresh(n)
    except DataError as e:
        db.rollback()
        msg = str(e).lower()
        if "too long" in msg or "data too long" in msg or "mediumtext" in msg or "field" in msg:
            raise ValueError("便签内容过长，已超过数据库上限")
        raise
    except SQLAlchemyError as e:
        db.rollback()
        raise ValueError(f"创建便签失败：{e}")
    return _note_to_dict(n)


def update_note(db: Session, note_id: int, data: schemas.NoteUpdate) -> Optional[dict]:
    n = db.query(models.Note).filter(models.Note.id == note_id).first()
    if not n:
        return None
    payload = data.model_dump(exclude_unset=True)
    for k, v in payload.items():
        setattr(n, k, v)
    try:
        db.commit()
        db.refresh(n)
    except DataError as e:
        db.rollback()
        msg = str(e).lower()
        if "too long" in msg or "data too long" in msg or "mediumtext" in msg or "field" in msg:
            raise ValueError("便签内容过长，已超过数据库上限")
        raise
    except SQLAlchemyError as e:
        db.rollback()
        raise ValueError(f"更新便签失败：{e}")
    return _note_to_dict(n)


def _empty_note_filter_stmt():
    """原始 SQL WHERE 子句，避免 SQLAlchemy OR 表达式在某些 dialect 下渲染成裸 or(...)。"""
    return text(
        "coalesce(pinned, 0) = 0 "
        "AND (tags IS NULL OR JSON_LENGTH(tags, '$') = 0) "
        "AND (content IS NULL OR TRIM(coalesce(content, '')) = '')"
    )


def count_empty_notes(db: Session) -> int:
    """统计空便签：正文为空白、标签为空、未置顶。"""
    return (
        db.query(models.Note)
        .filter(_empty_note_filter_stmt())
        .count()
    )


def purge_empty_notes(db: Session) -> int:
    """批量删除空便签，返回删除条数。"""
    count = count_empty_notes(db)
    if count > 0:
        db.query(models.Note).filter(_empty_note_filter_stmt()).delete(synchronize_session=False)
        db.commit()
    return count

def delete_note(db: Session, note_id: int) -> bool:
    n = db.query(models.Note).filter(models.Note.id == note_id).first()
    if not n:
        return False
    db.delete(n)
    db.commit()
    return True

def convert_note_to_task(
    db: Session,
    note_id: int,
    target_list_id: Optional[int] = None,
    add_to_calendar: bool = False,
) -> Optional[dict]:
    """便签 → 待办任务；add_to_calendar=True 则计划日期设为今天，便签删除。"""
    n = db.query(models.Note).filter(models.Note.id == note_id).first()
    if not n:
        return None

    task = models.TodoTask(
        title=note_title(n.content, "便签任务")[:255],
        content=n.content,
        list_id=target_list_id,
        planned_time=datetime.now() if add_to_calendar else None,
        priority=schemas.PriorityLevel.P2,
        workload_type=schemas.WorkloadType.SHORT_TERM,
        status=schemas.TaskStatus.NOT_STARTED,
    )
    db.add(task)
    db.flush()

    # 迁移标签
    for t in (n.tags or []):
        db.add(models.TodoTag(
            task_id=task.id,
            tag_name=t["tag_name"],
            tag_color=t.get("tag_color"),
        ))

    db.delete(n)
    db.commit()
    db.refresh(task)
    return {"task_id": task.id, "note_id": note_id, "add_to_calendar": add_to_calendar}
