from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

# 枚举类（与models保持一致）
class PriorityLevel(str, Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"

class QuadrantType(str, Enum):
    IMPORTANT_URGENT = "重要紧急"
    IMPORTANT_NOT_URGENT = "重要不紧急"
    NOT_IMPORTANT_URGENT = "紧急不重要"
    NOT_IMPORTANT_NOT_URGENT = "不重要不紧急"

class WorkloadType(str, Enum):
    SHORT_TERM = "短期任务"
    MEDIUM_TERM = "中期任务"
    LONG_TERM = "长期任务"
    PERIODIC = "周期任务"
    SCHEDULED = "定时任务"

class TaskStatus(str, Enum):
    NOT_STARTED = "未开始"
    PLANNING = "计划中"
    IN_PROGRESS = "进行中"
    PARTIAL_COMPLETED = "完成部分（挂起）"
    COMPLETED = "已完成"
    ABANDONED = "已放弃"
    SUSPENDED = "已挂起（停滞）"
    POSTPONED = "顺延"

# 附件Schema
class AttachmentBase(BaseModel):
    filename: str
    filetype: Optional[str] = None
    filesize: Optional[int] = None

class AttachmentCreate(AttachmentBase):
    pass

class AttachmentResponse(AttachmentBase):
    id: int
    task_id: int
    filepath: str
    created_at: datetime

    class Config:
        from_attributes = True

# 标签Schema
class TagBase(BaseModel):
    tag_name: str
    tag_color: Optional[str] = None

class TagCreate(TagBase):
    pass

class TagResponse(TagBase):
    id: int
    task_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# 清单Schema
class ListBase(BaseModel):
    name: str = Field(..., max_length=100, description="清单名称")
    color: Optional[str] = Field("#409eff", description="清单颜色")
    list_type: Optional[str] = Field("todo", pattern="^(todo|record)$", description="清单类型：todo待办 / record记录")
    show_on_calendar: Optional[bool] = Field(True, description="是否在日历视图显示")
    sort_order: Optional[int] = Field(0, description="排序")

class ListCreate(ListBase):
    pass

class ListUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = None
    list_type: Optional[str] = Field(None, pattern="^(todo|record)$")
    show_on_calendar: Optional[bool] = None
    sort_order: Optional[int] = None

class ListResponse(ListBase):
    id: int
    created_at: datetime
    task_count: int = 0

    class Config:
        from_attributes = True

# 笔记（计划/总结/目标/完成情况）
class NoteUpsert(BaseModel):
    scope: str = Field(..., description="范围: year/month/week")
    period: str = Field(..., max_length=20, description="周期: 2026 / 2026-11 / 2026-W45")
    kind: str = Field(..., description="类型: plan/summary/goal/review")
    content: Optional[str] = Field("", description="内容，支持markdown")

class NoteResponse(BaseModel):
    scope: str
    period: str
    kind: str
    content: Optional[str] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# 年度十二宫格（每月计划与总结）
class MonthOverviewItem(BaseModel):
    period: str
    content: Optional[str] = None

class YearOverviewResponse(BaseModel):
    year: int
    months: List[MonthOverviewItem]

# 检查单（模板 + 条目 + 实例化）
class ChecklistItemCreate(BaseModel):
    title: str = Field(..., max_length=255, description="检查项标题")
    content: Optional[str] = Field(None, description="检查项备注")

class ChecklistItemUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    content: Optional[str] = None
    sort_order: Optional[int] = None

class ChecklistCreate(BaseModel):
    title: str = Field(..., max_length=255, description="检查单模板名称")
    content: Optional[str] = Field(None, description="模板说明，支持markdown")
    list_id: Optional[int] = Field(None, description="默认归属清单")
    priority: Optional[PriorityLevel] = Field(PriorityLevel.P2, description="默认优先级")
    items: List[ChecklistItemCreate] = Field([], description="检查项列表")

class ChecklistUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    content: Optional[str] = None
    list_id: Optional[int] = None
    priority: Optional[PriorityLevel] = None

class ChecklistItemResponse(BaseModel):
    id: int
    title: str
    content: Optional[str] = None
    sort_order: Optional[int] = 0

    class Config:
        from_attributes = True

class ChecklistResponse(BaseModel):
    id: int
    title: str
    content: Optional[str] = None
    list_id: Optional[int] = None
    priority: Optional[PriorityLevel] = None
    item_count: int = 0
    items: List[ChecklistItemResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ChecklistInstantiate(BaseModel):
    date: Optional[str] = Field(None, description="计划日期 YYYY-MM-DD，缺省为今天")
    time: Optional[str] = Field(None, description="计划时间 HH:mm，缺省为全天")
    list_id: Optional[int] = Field(None, description="归属清单，缺省用模板默认清单")
    title: Optional[str] = Field(None, max_length=255, description="实例标题，缺省用模板名称")

# 任务基础Schema
class TaskBase(BaseModel):
    title: str = Field(..., max_length=255, description="任务标题")
    content: Optional[str] = Field(None, description="任务正文，支持markdown")
    priority: Optional[PriorityLevel] = Field(PriorityLevel.P2, description="优先级")
    quadrant: Optional[QuadrantType] = Field(None, description="四象限分类")
    workload_type: Optional[WorkloadType] = Field(WorkloadType.SHORT_TERM, description="工作量分类")
    status: Optional[TaskStatus] = Field(TaskStatus.NOT_STARTED, description="任务状态")
    is_milestone: Optional[bool] = Field(False, description="是否为里程碑")
    planned_time: Optional[datetime] = Field(None, description="计划时间")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="完成时间")
    time_end: Optional[datetime] = Field(None, description="时间段结束时间")
    reminder_offset: Optional[int] = Field(None, description="提醒提前分钟数")
    reminder_at: Optional[datetime] = Field(None, description="提醒时间")
    repeat_freq: Optional[str] = Field(None, description="重复频率 daily/weekly/monthly/yearly")
    repeat_end_type: Optional[str] = Field(None, description="重复结束方式 never/until/count")
    repeat_until: Optional[datetime] = Field(None, description="重复结束日期")
    repeat_count: Optional[int] = Field(None, description="重复总次数")
    progress_description: Optional[str] = Field(None, description="完成情况描述")
    completion_log: Optional[str] = Field(None, description="完成日志")
    parent_id: Optional[int] = Field(None, description="父任务ID")
    list_id: Optional[int] = Field(None, description="所属清单ID")
    sort_order: Optional[int] = Field(0, description="排序")
    is_template: Optional[bool] = Field(False, description="是否为检查单模板数据")
    template_id: Optional[int] = Field(None, description="来源检查单模板ID")
    duration: Optional[int] = Field(0, description="累计计时时长（秒）")
    timer_started_at: Optional[datetime] = Field(None, description="当前计时开始时间，非空表示正在计时")

# 创建任务
class TaskCreate(TaskBase):
    tags: Optional[List[TagCreate]] = Field([], description="标签列表")

# 更新任务
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    content: Optional[str] = None
    priority: Optional[PriorityLevel] = None
    quadrant: Optional[QuadrantType] = None
    workload_type: Optional[WorkloadType] = None
    status: Optional[TaskStatus] = None
    is_milestone: Optional[bool] = None
    planned_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    time_end: Optional[datetime] = None
    reminder_offset: Optional[int] = None
    reminder_at: Optional[datetime] = None
    repeat_freq: Optional[str] = None
    repeat_end_type: Optional[str] = None
    repeat_until: Optional[datetime] = None
    repeat_count: Optional[int] = None
    progress_description: Optional[str] = None
    completion_log: Optional[str] = None
    parent_id: Optional[int] = None
    list_id: Optional[int] = None
    sort_order: Optional[int] = None
    is_archived: Optional[bool] = None
    archived_at: Optional[datetime] = None
    is_template: Optional[bool] = None
    template_id: Optional[int] = None
    duration: Optional[int] = None
    timer_started_at: Optional[datetime] = None

# 任务响应
class TaskResponse(TaskBase):
    id: int
    is_archived: Optional[bool] = False
    archived_at: Optional[datetime] = None
    repeat_done_count: Optional[int] = 0
    created_at: datetime
    updated_at: datetime
    attachments: List[AttachmentResponse] = []
    tags: List[TagResponse] = []

    class Config:
        from_attributes = True

# 任务树形响应（包含子任务）
class TaskTreeResponse(TaskResponse):
    children: List["TaskTreeResponse"] = []

    @field_validator("children", mode="before")
    @classmethod
    def children_none_to_list(cls, value):
        return value or []

# 任务列表响应
class TaskListResponse(BaseModel):
    total: int
    tasks: List[TaskResponse]
    page: int
    page_size: int

# 统计响应
class TaskStatsResponse(BaseModel):
    total: int
    by_status: dict
    by_priority: dict
    by_workload: dict
    completed_today: int
    created_today: int
    archived: int = 0

# ==================== 便签 ====================

class NoteTag(BaseModel):
    """便签内嵌标签，不再独立成表"""
    tag_name: str
    tag_color: Optional[str] = None

class NoteBase(BaseModel):
    content: Optional[str] = Field(None, description="正文 markdown；首段（到空行为止）作为标题")
    pinned: Optional[bool] = Field(False, description="是否置顶")

class NoteCreate(NoteBase):
    tags: Optional[List[NoteTag]] = Field(default_factory=list, description="标签数组")

class NoteUpdate(BaseModel):
    content: Optional[str] = None
    pinned: Optional[bool] = None
    tags: Optional[List[NoteTag]] = Field(None, description="标签全量替换")

class NoteItemResponse(NoteBase):
    id: int
    created_at: datetime
    updated_at: datetime
    tags: List[NoteTag] = []

    class Config:
        from_attributes = True

class NoteListResponse(BaseModel):
    total: int
    notes: List[NoteItemResponse]

class NoteConvertRequest(BaseModel):
    target_list_id: Optional[int] = Field(None, description="转 todo 时的目标清单")