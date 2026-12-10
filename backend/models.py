from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, JSON, UniqueConstraint
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from database import Base

# 任务优先级枚举
class PriorityLevel(str, enum.Enum):
    P0 = "P0"  # 最高优先级
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"  # 最低优先级

# 四象限分类
class QuadrantType(str, enum.Enum):
    IMPORTANT_URGENT = "重要紧急"
    IMPORTANT_NOT_URGENT = "重要不紧急"
    NOT_IMPORTANT_URGENT = "紧急不重要"
    NOT_IMPORTANT_NOT_URGENT = "不重要不紧急"

# 工作量分类
class WorkloadType(str, enum.Enum):
    SHORT_TERM = "短期任务"
    MEDIUM_TERM = "中期任务"
    LONG_TERM = "长期任务"
    PERIODIC = "周期任务"
    SCHEDULED = "定时任务"

# 完成状态
class TaskStatus(str, enum.Enum):
    NOT_STARTED = "未开始"
    PLANNING = "计划中"
    IN_PROGRESS = "进行中"
    PARTIAL_COMPLETED = "完成部分（挂起）"
    COMPLETED = "已完成"
    ABANDONED = "已放弃"
    SUSPENDED = "已挂起（停滞）"
    POSTPONED = "顺延"

# 清单类型
class ListType(str, enum.Enum):
    TODO = "todo"      # 待办清单：进工作台，排期后才进日历
    RECORD = "record"  # 记录清单：只进日历，不进工作台、不判逾期

# 清单表
class TodoList(Base):
    __tablename__ = "self_system_todo_lists"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="清单名称")
    color = Column(String(20), default="#409eff", comment="清单颜色")
    list_type = Column(String(10), default="todo", comment="清单类型：todo/record")
    show_on_calendar = Column(Boolean, default=True, comment="是否在日历视图（周/月/年）显示")
    sort_order = Column(Integer, default=0, comment="排序")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    tasks = relationship("TodoTask", back_populates="task_list")

# 主任务表
class TodoTask(Base):
    __tablename__ = "self_system_todo"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # 基本信息
    title = Column(String(255), nullable=False, comment="标题")
    content = Column(Text, nullable=True, comment="正文，支持markdown")

    # 优先级和分类
    priority = Column(Enum(PriorityLevel), default=PriorityLevel.P2, comment="紧急程度P0-P3")
    quadrant = Column(Enum(QuadrantType), nullable=True, comment="四象限分类")
    workload_type = Column(Enum(WorkloadType), default=WorkloadType.SHORT_TERM, comment="工作量分类")

    # 状态
    status = Column(Enum(TaskStatus), default=TaskStatus.NOT_STARTED, comment="完成情况")
    is_milestone = Column(Boolean, default=False, comment="是否为里程碑")

    # 时间相关
    planned_time = Column(DateTime, nullable=True, comment="计划时间（为空表示未排期）")
    start_time = Column(DateTime, nullable=True, comment="开始时间")
    end_time = Column(DateTime, nullable=True, comment="完成时间")

    # 时间段与提醒
    time_end = Column(DateTime, nullable=True, comment="时间段结束时间（planned_time 为开始）")
    reminder_offset = Column(Integer, nullable=True, comment="提醒提前分钟数，空表示自定义或不提醒")
    reminder_at = Column(DateTime, nullable=True, comment="提醒时间")

    # 重复
    repeat_freq = Column(String(20), nullable=True, comment="重复频率 daily/weekly/monthly/yearly")
    repeat_end_type = Column(String(10), nullable=True, comment="重复结束方式 never/until/count")
    repeat_until = Column(DateTime, nullable=True, comment="重复结束日期")
    repeat_count = Column(Integer, nullable=True, comment="重复总次数")
    repeat_done_count = Column(Integer, default=0, comment="已完成的重复次数")

    # 进展描述
    progress_description = Column(Text, nullable=True, comment="完成情况描述/进展")
    completion_log = Column(Text, nullable=True, comment="完成日志记录")

    # 层级关系
    parent_id = Column(Integer, ForeignKey("self_system_todo.id"), nullable=True, comment="父任务ID")

    # 清单与归档
    list_id = Column(Integer, ForeignKey("self_system_todo_lists.id"), nullable=True, comment="所属清单ID")
    sort_order = Column(Integer, default=0, comment="手动排序")
    is_archived = Column(Boolean, default=False, comment="是否已归档")
    archived_at = Column(DateTime, nullable=True, comment="归档时间")

    # 检查单：模板本体及其条目 is_template=True；由模板生成的实例记录 template_id
    is_template = Column(Boolean, default=False, comment="是否为检查单模板（含模板条目）")
    template_id = Column(Integer, nullable=True, comment="来源检查单模板ID")

    # 计时：累计秒数 + 当前计时开始时间（非空表示正在计时）
    duration = Column(Integer, default=0, comment="累计计时时长（秒）")
    timer_started_at = Column(DateTime, nullable=True, comment="当前计时开始时间，非空表示正在计时中")

    # 元数据
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 关系
    children = relationship("TodoTask", back_populates="parent")
    parent = relationship("TodoTask", back_populates="children", remote_side=[id])
    task_list = relationship("TodoList", back_populates="tasks")
    attachments = relationship("TodoAttachment", back_populates="task", cascade="all, delete-orphan")
    tags = relationship("TodoTag", back_populates="task", cascade="all, delete-orphan")

# 附件表
class TodoAttachment(Base):
    __tablename__ = "self_system_todo_attachments"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("self_system_todo.id"), nullable=False, comment="关联任务ID")

    filename = Column(String(255), nullable=False, comment="文件名")
    filepath = Column(String(500), nullable=False, comment="文件路径")
    filetype = Column(String(50), nullable=True, comment="文件类型")
    filesize = Column(Integer, nullable=True, comment="文件大小(字节)")

    created_at = Column(DateTime, default=datetime.now, comment="上传时间")

    # 关系
    task = relationship("TodoTask", back_populates="attachments")

# 标签表
class TodoTag(Base):
    __tablename__ = "self_system_todo_tags"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("self_system_todo.id"), nullable=False, comment="关联任务ID")

    tag_name = Column(String(50), nullable=False, comment="标签名称")
    tag_color = Column(String(20), nullable=True, comment="标签颜色")

    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # 关系
    task = relationship("TodoTask", back_populates="tags")

# 计划/总结笔记表（年/月/周维度）
class TodoNote(Base):
    __tablename__ = "self_system_todo_plans"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    scope = Column(String(10), nullable=False, index=True, comment="范围: year/month/week")
    period = Column(String(20), nullable=False, index=True, comment="周期: 2026 / 2026-11 / 2026-W45")
    kind = Column(String(10), nullable=False, comment="类型: note（计划与总结合并）")
    content = Column(Text, nullable=True, comment="内容，支持markdown")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        UniqueConstraint("scope", "period", "kind", name="uq_note_scope_period_kind"),
    )

# ==================== 自由便签 ====================

# 自由便签（单表：正文内嵌标签，标题取正文首段，无分组、无独立标题字段）
class Note(Base):
    __tablename__ = "self_system_todo_notes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    content = Column(MEDIUMTEXT, nullable=True, comment="正文，支持markdown；首段（到空行为止）作为标题")
    pinned = Column(Boolean, default=False, comment="是否置顶")
    tags = Column(JSON, default=list, comment="标签数组 [{'tag_name':..., 'tag_color':...}]")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")