from fastapi import FastAPI, APIRouter, Depends, HTTPException, UploadFile, File, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date as date_cls, time as time_cls, timedelta
import os
import shutil
from pathlib import Path

from config import settings
from database import Base, engine, get_db, ensure_schema
from models import TodoTask, TodoAttachment, TodoTag, TodoList, Note as NoteModel
from schemas import (
    TaskCreate, TaskUpdate, TaskResponse, TaskListResponse,
    TaskTreeResponse, TaskStatsResponse, AttachmentResponse,
    TagCreate, TagResponse, ListCreate, ListUpdate, ListResponse,
    NoteUpsert, NoteResponse, YearOverviewResponse,
    ChecklistCreate, ChecklistUpdate, ChecklistResponse,
    ChecklistItemCreate, ChecklistItemUpdate, ChecklistItemResponse,
    ChecklistInstantiate,
    NoteCreate, NoteUpdate, NoteItemResponse,
    NoteListResponse, NoteConvertRequest
)
import crud
import schemas
import kb

# 创建数据库表，并为已有表补齐新增字段
Base.metadata.create_all(bind=engine)
ensure_schema()

# 创建FastAPI应用
app = FastAPI(
    title="Self System Todo API",
    description="个人todo任务管理系统API",
    version="1.0.0",
    docs_url="/api/todo/docs",
    redoc_url="/api/todo/redoc"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 确保上传目录存在
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# 创建API路由
api_router = APIRouter(prefix=settings.API_PREFIX, tags=["Todo"])

# ==================== 任务相关API ====================

@api_router.get("/", tags=["Root"])
def read_root():
    return {
        "message": "Self System Todo API",
        "version": "1.0.0",
        "docs": f"{settings.API_PREFIX}/docs"
    }

def parse_day(value: Optional[str]) -> datetime:
    """把 YYYY-MM-DD 解析为当天 0 点，缺省返回今天。"""
    if not value:
        return datetime.now()
    try:
        return datetime.combine(date_cls.fromisoformat(value[:10]), time_cls.min)
    except ValueError:
        return datetime.now()

@api_router.post("/tasks/", response_model=TaskResponse, status_code=201, tags=["Tasks"])
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """创建新任务"""
    return crud.create_task(db=db, task=task)

@api_router.get("/tasks/", response_model=TaskListResponse, tags=["Tasks"])
def get_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    status: Optional[str] = None,
    priority: Optional[str] = None,
    parent_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    keyword: Optional[str] = None,
    is_archived: Optional[bool] = False,
    list_id: Optional[int] = None,
    inbox: bool = False,
    unscheduled: bool = False,
    only_parent: bool = False,
    parent_ids: Optional[str] = Query(None, description="父任务ID，逗号分隔"),
    sort_by: str = "planned_time",
    order: str = "asc",
    db: Session = Depends(get_db)
):
    """获取任务列表（支持筛选、排序和分页）"""
    skip = (page - 1) * page_size

    # 枚举转换
    status_enum = schemas.TaskStatus(status) if status else None
    priority_enum = schemas.PriorityLevel(priority) if priority else None
    parent_id_list = None
    if parent_ids:
        parent_id_list = [int(x) for x in parent_ids.split(",") if x.strip().isdigit()]

    total, tasks = crud.get_tasks(
        db=db,
        skip=skip,
        limit=page_size,
        status=status_enum,
        priority=priority_enum,
        parent_id=parent_id,
        start_date=start_date,
        end_date=end_date,
        keyword=keyword,
        is_archived=is_archived,
        list_id=list_id,
        inbox=inbox,
        unscheduled=unscheduled,
        only_parent=only_parent,
        parent_ids=parent_id_list,
        sort_by=sort_by,
        order=order
    )

    return {
        "total": total,
        "tasks": tasks,
        "page": page,
        "page_size": page_size
    }

@api_router.get("/tasks/workbench", tags=["Tasks"])
def get_workbench(
    date: Optional[str] = Query(None, description="日期 YYYY-MM-DD，缺省为今天"),
    list_id: Optional[List[int]] = Query(None, description="清单ID（可多选，不传=全部）"),
    db: Session = Depends(get_db)
):
    """工作台：某一天的任务、逾期任务和完成进度"""
    day = parse_day(date)
    data = crud.get_workbench(db=db, day=day, list_ids=list_id)
    return {
        "date": data["date"],
        "tasks": [TaskResponse.model_validate(t) for t in data["tasks"]],
        "overdue": [TaskResponse.model_validate(t) for t in data["overdue"]],
        "suspended": [TaskResponse.model_validate(t) for t in data["suspended"]],
        "stats": data["stats"]
    }

@api_router.get("/tasks/range", response_model=List[TaskResponse], tags=["Tasks"])
def get_tasks_range(
    start: str = Query(..., description="开始日期 YYYY-MM-DD"),
    end: str = Query(..., description="结束日期 YYYY-MM-DD（不含）"),
    archived: bool = False,
    only_parent: bool = False,
    list_id: Optional[List[int]] = Query(None, description="清单ID（可多选，不传=全部）"),
    include_inbox: bool = True,
    calendar_only: bool = False,
    db: Session = Depends(get_db)
):
    """按日期范围获取任务（周视图 / 月视图）"""
    start_dt = parse_day(start)
    end_dt = parse_day(end)
    if end_dt <= start_dt:
        end_dt = start_dt + timedelta(days=1)
    return crud.get_tasks_range(
        db=db, start_date=start_dt, end_date=end_dt,
        archived=archived, only_parent=only_parent,
        list_ids=list_id, include_inbox=include_inbox,
        calendar_only=calendar_only
    )

@api_router.get("/tasks/archived", response_model=TaskListResponse, tags=["Tasks"])
def get_archived_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取归档任务"""
    total, tasks = crud.get_tasks(
        db=db,
        skip=(page - 1) * page_size,
        limit=page_size,
        keyword=keyword,
        is_archived=True,
        sort_by="created_at",
        order="desc"
    )
    return {
        "total": total,
        "tasks": tasks,
        "page": page,
        "page_size": page_size
    }

@api_router.get("/tasks/today", response_model=List[TaskResponse], tags=["Tasks"])
def get_today_tasks(date: Optional[str] = None, db: Session = Depends(get_db)):
    """获取某天的任务"""
    return crud.get_today_tasks(db=db, day=parse_day(date))

@api_router.get("/tasks/week", response_model=List[TaskResponse], tags=["Tasks"])
def get_week_tasks(date: Optional[str] = None, db: Session = Depends(get_db)):
    """获取某天所在周的任务"""
    return crud.get_week_tasks(db=db, day=parse_day(date))

@api_router.get("/tasks/month", response_model=List[TaskResponse], tags=["Tasks"])
def get_month_tasks(date: Optional[str] = None, db: Session = Depends(get_db)):
    """获取某天所在月的任务"""
    return crud.get_month_tasks(db=db, day=parse_day(date))

@api_router.get("/tasks/year-stats", tags=["Tasks"])
def get_year_stats(
    year: int = Query(..., description="年份，如 2026"),
    list_id: Optional[List[int]] = Query(None, description="清单ID（可多选，不传=全部）"),
    db: Session = Depends(get_db)
):
    """年度统计：12 个月的任务总量与完成量（含归档）"""
    return {"year": year, "months": crud.get_year_stats(db=db, year=year, list_ids=list_id)}

@api_router.get("/tasks/tree", response_model=List[TaskTreeResponse], tags=["Tasks"])
def get_root_tasks_tree(db: Session = Depends(get_db)):
    """获取根任务树（包含所有子任务）"""
    root_tasks = crud.get_root_tasks(db=db)
    return root_tasks

@api_router.get("/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
def get_task(task_id: int, db: Session = Depends(get_db)):
    """获取单个任务详情"""
    task = crud.get_task(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.get("/tasks/{task_id}/tree", response_model=TaskTreeResponse, tags=["Tasks"])
def get_task_tree(task_id: int, db: Session = Depends(get_db)):
    """获取任务树（包含子任务）"""
    task = crud.get_task_tree(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.put("/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    """更新任务"""
    task = crud.update_task(db=db, task_id=task_id, task_update=task_update)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.delete("/tasks/{task_id}", tags=["Tasks"])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除任务"""
    success = crud.delete_task(db=db, task_id=task_id)
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"message": "任务已删除"}

@api_router.patch("/tasks/{task_id}/status", response_model=TaskResponse, tags=["Tasks"])
def update_task_status(
    task_id: int,
    status: str,
    db: Session = Depends(get_db)
):
    """快速更新任务状态"""
    task_update = TaskUpdate(status=schemas.TaskStatus(status))
    task = crud.update_task(db=db, task_id=task_id, task_update=task_update)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.patch("/tasks/{task_id}/complete", response_model=TaskResponse, tags=["Tasks"])
def complete_task(
    task_id: int,
    completed: bool = True,
    db: Session = Depends(get_db)
):
    """勾选完成 / 取消完成"""
    task = crud.set_task_completed(db=db, task_id=task_id, completed=completed)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.post("/tasks/{task_id}/archive", response_model=TaskResponse, tags=["Tasks"])
def archive_task(task_id: int, db: Session = Depends(get_db)):
    """归档任务"""
    task = crud.set_task_archived(db=db, task_id=task_id, archived=True)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@api_router.post("/tasks/{task_id}/unarchive", response_model=TaskResponse, tags=["Tasks"])
def unarchive_task(task_id: int, db: Session = Depends(get_db)):
    """从归档恢复任务"""
    task = crud.set_task_archived(db=db, task_id=task_id, archived=False)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

# ==================== 清单API ====================

@api_router.get("/lists/", response_model=List[ListResponse], tags=["Lists"])
def get_lists(db: Session = Depends(get_db)):
    """获取所有清单（含未完成任务数）"""
    return crud.get_lists(db=db)

@api_router.post("/lists/", response_model=ListResponse, status_code=201, tags=["Lists"])
def create_list(data: ListCreate, db: Session = Depends(get_db)):
    """新建清单"""
    db_list = crud.create_list(db=db, data=data)
    return {
        "id": db_list.id,
        "name": db_list.name,
        "color": db_list.color,
        "list_type": db_list.list_type,
        "show_on_calendar": db_list.show_on_calendar,
        "sort_order": db_list.sort_order,
        "created_at": db_list.created_at,
        "task_count": 0
    }

@api_router.put("/lists/{list_id}", response_model=ListResponse, tags=["Lists"])
def update_list(list_id: int, data: ListUpdate, db: Session = Depends(get_db)):
    """更新清单"""
    db_list = crud.update_list(db=db, list_id=list_id, data=data)
    if db_list is None:
        raise HTTPException(status_code=404, detail="清单不存在")
    return {
        "id": db_list.id,
        "name": db_list.name,
        "color": db_list.color,
        "list_type": db_list.list_type,
        "show_on_calendar": db_list.show_on_calendar,
        "sort_order": db_list.sort_order,
        "created_at": db_list.created_at,
        "task_count": 0
    }

@api_router.delete("/lists/{list_id}", tags=["Lists"])
def delete_list(list_id: int, db: Session = Depends(get_db)):
    """删除清单（清单内任务回到收集箱）"""
    success = crud.delete_list(db=db, list_id=list_id)
    if not success:
        raise HTTPException(status_code=404, detail="清单不存在")
    return {"message": "清单已删除"}

# ==================== 检查单API ====================

def _checklist_payload(template, items):
    return {
        "id": template.id,
        "title": template.title,
        "content": template.content,
        "list_id": template.list_id,
        "priority": template.priority,
        "item_count": len(items),
        "items": items,
        "created_at": template.created_at,
        "updated_at": template.updated_at,
    }

@api_router.get("/checklists/", response_model=List[ChecklistResponse], tags=["Checklists"])
def get_checklists(db: Session = Depends(get_db)):
    """获取全部检查单模板（含检查项）"""
    return [_checklist_payload(row["template"], row["items"]) for row in crud.get_checklists(db=db)]

@api_router.post("/checklists/", response_model=ChecklistResponse, status_code=201, tags=["Checklists"])
def create_checklist(data: ChecklistCreate, db: Session = Depends(get_db)):
    """新建检查单模板"""
    template = crud.create_checklist(db=db, data=data)
    return _checklist_payload(template, crud.get_checklist_items(db=db, checklist_id=template.id))

@api_router.get("/checklists/{checklist_id}", response_model=ChecklistResponse, tags=["Checklists"])
def get_checklist(checklist_id: int, db: Session = Depends(get_db)):
    """获取单个检查单模板"""
    template = crud.get_checklist(db=db, checklist_id=checklist_id)
    if template is None:
        raise HTTPException(status_code=404, detail="检查单不存在")
    return _checklist_payload(template, crud.get_checklist_items(db=db, checklist_id=checklist_id))

@api_router.put("/checklists/{checklist_id}", response_model=ChecklistResponse, tags=["Checklists"])
def update_checklist(checklist_id: int, data: ChecklistUpdate, db: Session = Depends(get_db)):
    """更新检查单模板"""
    template = crud.update_checklist(db=db, checklist_id=checklist_id, data=data)
    if template is None:
        raise HTTPException(status_code=404, detail="检查单不存在")
    return _checklist_payload(template, crud.get_checklist_items(db=db, checklist_id=checklist_id))

@api_router.delete("/checklists/{checklist_id}", tags=["Checklists"])
def delete_checklist(checklist_id: int, db: Session = Depends(get_db)):
    """删除检查单模板（连同检查项）"""
    if not crud.delete_checklist(db=db, checklist_id=checklist_id):
        raise HTTPException(status_code=404, detail="检查单不存在")
    return {"message": "检查单已删除"}

@api_router.post("/checklists/{checklist_id}/items", response_model=ChecklistItemResponse, status_code=201, tags=["Checklists"])
def add_checklist_item(checklist_id: int, data: ChecklistItemCreate, db: Session = Depends(get_db)):
    """新增检查项"""
    item = crud.add_checklist_item(db=db, checklist_id=checklist_id, data=data)
    if item is None:
        raise HTTPException(status_code=404, detail="检查单不存在")
    return item

@api_router.put("/checklist-items/{item_id}", response_model=ChecklistItemResponse, tags=["Checklists"])
def update_checklist_item(item_id: int, data: ChecklistItemUpdate, db: Session = Depends(get_db)):
    """更新检查项"""
    item = crud.update_checklist_item(db=db, item_id=item_id, data=data)
    if item is None:
        raise HTTPException(status_code=404, detail="检查项不存在")
    return item

@api_router.delete("/checklist-items/{item_id}", tags=["Checklists"])
def delete_checklist_item(item_id: int, db: Session = Depends(get_db)):
    """删除检查项"""
    if not crud.delete_checklist_item(db=db, item_id=item_id):
        raise HTTPException(status_code=404, detail="检查项不存在")
    return {"message": "检查项已删除"}

@api_router.post("/checklists/{checklist_id}/instantiate", response_model=TaskResponse, status_code=201, tags=["Checklists"])
def instantiate_checklist(checklist_id: int, data: ChecklistInstantiate, db: Session = Depends(get_db)):
    """把检查单模板生成为一条真实任务（关联日期/清单）"""
    planned = parse_day(data.date)
    if data.time:
        try:
            hour, minute = [int(x) for x in data.time.split(":")[:2]]
            planned = planned.replace(hour=hour, minute=minute)
        except ValueError:
            raise HTTPException(status_code=422, detail="时间格式应为 HH:mm")
    instance = crud.instantiate_checklist(
        db=db,
        checklist_id=checklist_id,
        planned_time=planned,
        list_id=data.list_id,
        title=(data.title or "").strip() or None,
    )
    if instance is None:
        raise HTTPException(status_code=404, detail="检查单不存在")
    return instance

# ==================== 周期性计划/总结笔记API ====================

@api_router.get("/periodic-notes/year-overview", response_model=YearOverviewResponse, tags=["PeriodicNotes"])
def get_year_overview(year: int = Query(..., description="年份"), db: Session = Depends(get_db)):
    """年度十二宫格：12 个月的总目标与完成情况"""
    return {"year": year, "months": crud.get_month_overview(db=db, year=year)}

@api_router.get("/periodic-notes/", response_model=List[NoteResponse], tags=["PeriodicNotes"])
def get_periodic_notes_endpoint(scope: str = Query(..., description="year/month/week"), period: str = Query(..., description="周期"), db: Session = Depends(get_db)):
    """获取某个周期的所有计划/总结笔记"""
    return crud.get_periodic_notes(db=db, scope=scope, period=period)

@api_router.put("/periodic-notes/", response_model=NoteResponse, tags=["PeriodicNotes"])
def upsert_note(data: NoteUpsert, db: Session = Depends(get_db)):
    """保存（创建或更新）一条计划/总结笔记"""
    if data.scope not in {"year", "month", "week"}:
        raise HTTPException(status_code=422, detail="scope 必须是 year/month/week")
    if data.kind != "note":
        raise HTTPException(status_code=422, detail="kind 必须是 note")
    return crud.upsert_periodic_note(db=db, scope=data.scope, period=data.period, kind=data.kind, content=data.content or "")

# ==================== 统计API ====================

@api_router.get("/stats/", response_model=TaskStatsResponse, tags=["Stats"])
def get_task_stats(db: Session = Depends(get_db)):
    """获取任务统计信息"""
    stats = crud.get_task_stats(db=db)
    return stats

# ==================== 附件相关API ====================

@api_router.post("/tasks/{task_id}/attachments/", response_model=AttachmentResponse, tags=["Attachments"])
def upload_attachment(
    task_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传附件"""
    # 检查任务是否存在
    task = crud.get_task(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 检查文件大小
    if file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超出限制")

    # 保存文件
    file_location = os.path.join(
        settings.UPLOAD_DIR,
        f"{task_id}_{file.filename}"
    )

    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 创建附件记录
    attachment = crud.add_attachment(
        db=db,
        task_id=task_id,
        filename=file.filename,
        filepath=file_location,
        filetype=file.content_type,
        filesize=file.size
    )

    return attachment

@api_router.get("/tasks/{task_id}/attachments/", response_model=List[AttachmentResponse], tags=["Attachments"])
def get_task_attachments(task_id: int, db: Session = Depends(get_db)):
    """获取任务的附件列表"""
    task = crud.get_task(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task.attachments

@api_router.delete("/attachments/{attachment_id}", tags=["Attachments"])
def delete_attachment(attachment_id: int, db: Session = Depends(get_db)):
    """删除附件"""
    # 查询附件
    attachment = db.query(TodoAttachment).filter(
        TodoAttachment.id == attachment_id
    ).first()

    if not attachment:
        raise HTTPException(status_code=404, detail="附件不存在")

    # 删除文件
    if os.path.exists(attachment.filepath):
        os.remove(attachment.filepath)

    # 删除记录
    success = crud.delete_attachment(db=db, attachment_id=attachment_id)
    return {"message": "附件已删除"}

# ==================== 标签相关API ====================

@api_router.post("/tasks/{task_id}/tags/", response_model=TagResponse, tags=["Tags"])
def create_tag(
    task_id: int,
    tag: TagCreate,
    db: Session = Depends(get_db)
):
    """添加标签"""
    task = crud.get_task(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")

    tag_record = crud.add_tag(
        db=db,
        task_id=task_id,
        tag_name=tag.tag_name,
        tag_color=tag.tag_color
    )
    return tag_record

@api_router.get("/tasks/{task_id}/tags/", response_model=List[TagResponse], tags=["Tags"])
def get_task_tags(task_id: int, db: Session = Depends(get_db)):
    """获取任务的标签列表"""
    task = crud.get_task(db=db, task_id=task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task.tags

@api_router.delete("/tags/{tag_id}", tags=["Tags"])
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    """删除标签"""
    success = crud.delete_tag(db=db, tag_id=tag_id)
    if not success:
        raise HTTPException(status_code=404, detail="标签不存在")
    return {"message": "标签已删除"}

# ==================== 自由便签 ====================
# 单表 model.Note：正文即内容，标题取首段，tags 是 JSON 数组，无分组

@api_router.get("/notes/", response_model=NoteListResponse, tags=["Notes"])
def list_notes(
    keyword: Optional[str] = Query(None, description="正文搜索"),
    page: int = Query(1, ge=1),
    page_size: int = Query(500, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """列出便签（置顶优先，更新时间倒序）"""
    total, notes = crud.list_notes(db=db, keyword=keyword, page=page, page_size=page_size)
    return {"total": total, "notes": notes}

@api_router.get("/notes/{note_id}", response_model=NoteItemResponse, tags=["Notes"])
def get_note(note_id: int, db: Session = Depends(get_db)):
    """获取单个便签"""
    n = crud.get_note(db=db, note_id=note_id)
    if not n:
        raise HTTPException(status_code=404, detail="便签不存在")
    return n

@api_router.post("/notes/", response_model=NoteItemResponse, status_code=201, tags=["Notes"])
def create_note(data: NoteCreate, db: Session = Depends(get_db)):
    """新建便签"""
    try:
        return crud.create_note(db=db, data=data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@api_router.put("/notes/{note_id}", response_model=NoteItemResponse, tags=["Notes"])
def update_note(note_id: int, data: NoteUpdate, db: Session = Depends(get_db)):
    """更新便签；tags 传了=全量替换"""
    try:
        n = crud.update_note(db=db, note_id=note_id, data=data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    if not n:
        raise HTTPException(status_code=404, detail="便签不存在")
    return n

@api_router.get("/notes/empty/count", tags=["Notes"])
def get_empty_note_count(db: Session = Depends(get_db)):
    """统计空便签数量"""
    return {"count": crud.count_empty_notes(db=db)}

@api_router.delete("/notes/empty", tags=["Notes"])
def delete_empty_notes(
    force: bool = False,
    db: Session = Depends(get_db),
):
    """批量删除空便签（正文空白、标签为空、未置顶）。
    默认只删 ≤5 条；超过时必须 force=true，防止误删。
    """
    total = crud.count_empty_notes(db=db)
    threshold = 5
    if total > threshold and not force:
        raise HTTPException(
            status_code=400,
            detail=(
                f"检测到 {total} 条空便签，超过安全阈值 {threshold}。"
                f"如需强制删除，请带 ?force=1 调用。"
            ),
        )
    removed = crud.purge_empty_notes(db=db)
    return {"removed": removed}

@api_router.delete("/notes/{note_id}", tags=["Notes"])
def delete_note(note_id: int, db: Session = Depends(get_db)):
    """删除便签"""
    if not crud.delete_note(db=db, note_id=note_id):
        raise HTTPException(status_code=404, detail="便签不存在")
    return {"message": "便签已删除"}

@api_router.post("/notes/{note_id}/convert", tags=["Notes"])
def convert_note_to_task(
    note_id: int,
    add_to_calendar: bool = Query(False, description="是否同时加入日历（计划日期=今天）"),
    req: Optional[NoteConvertRequest] = None,
    db: Session = Depends(get_db),
):
    """便签转待办，转完后原便签自动删除"""
    target_list_id = req.target_list_id if req else None
    result = crud.convert_note_to_task(
        db=db, note_id=note_id,
        target_list_id=target_list_id,
        add_to_calendar=add_to_calendar,
    )
    if not result:
        raise HTTPException(status_code=404, detail="便签不存在")
    return result

# 注册路由
app.include_router(api_router)

# ==================== 知识库API ====================
# 本地 Markdown 知识库（文件树 / 读写 / 搜索 / 右键管理）
app.include_router(kb.router, prefix=settings.API_PREFIX, tags=["KnowledgeBase"])

# ==================== 前端静态文件服务 ====================

# 前端构建输出目录（相对于backend目录）
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")

# 挂载静态资源目录（CSS/JS/图片等）
if os.path.exists(FRONTEND_DIST):
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    # 前端路由回退：所有非API请求都返回index.html（支持Vue Router的history模式）
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str, request: Request):
        """
        前端路由回退处理：
        - /api/todo/* 已经被APIRouter处理，不会走到这里
        - 其他路径尝试返回对应的静态文件
        - 找不到文件则返回index.html（交给Vue Router处理）
        """
        # 排除API路径
        if full_path.startswith("api/todo"):
            raise HTTPException(status_code=404, detail="Not Found")

        # 尝试返回静态文件
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)

        # 返回index.html（Vue Router的history模式）
        index_path = os.path.join(FRONTEND_DIST, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)

        return HTMLResponse("<h1>前端未构建</h1><p>请先运行 <code>npm run build</code></p>", status_code=404)

# 运行应用
if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("Self System Todo 测试服务器")
    print("=" * 50)
    print(f"访问地址: http://localhost:8011")
    print(f"API文档:  http://localhost:8011/api/todo/docs")
    print(f"API前缀:  {settings.API_PREFIX}")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8011)