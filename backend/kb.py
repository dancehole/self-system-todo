"""知识库：本地 Markdown 文件树与读写 API。

权限设计（预留）：
- 当前为单人使用，current_permissions() 固定返回 owner 全权限；
- 所有路由通过 require_read / require_write 依赖注入做校验，
  未来接入多用户时只需替换 current_permissions() 的实现（例如从 token 解析角色），
  路由层无需改动。
"""
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import mimetypes
import os
import shutil

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import settings

router = APIRouter(prefix="/kb", tags=["KnowledgeBase"])

# 可在知识库中打开的文本文件
READABLE_EXT = {".md", ".markdown", ".txt"}
# 允许通过 /raw 提供给前端渲染的静态资源（图片 / PDF / 文本）
STATIC_EXT = READABLE_EXT | {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".pdf"}
# 不展示、不可进入的目录
IGNORED_DIRS = {".git", ".obsidian", "__pycache__", "node_modules", ".trash"}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 单个文本文件 5MB 上限


# ==================== 权限（预留多用户 / 只读角色） ====================

def current_permissions() -> dict:
    """返回当前请求者的知识库权限。

    单人模式：owner 全权限。未来接入登录体系后在此解析真实角色即可。
    """
    return {
        "role": "owner",
        "can_read": True,
        "can_write": True,
        "can_delete": True,
        "can_manage": True,
    }


def require_read() -> dict:
    perm = current_permissions()
    if not perm["can_read"]:
        raise HTTPException(status_code=403, detail="当前身份没有读取权限")
    return perm


def require_write() -> dict:
    perm = current_permissions()
    if not perm["can_write"]:
        raise HTTPException(status_code=403, detail="当前身份没有写入权限")
    return perm


# ==================== 路径与工具 ====================

def _root() -> Path:
    root = settings.notebooks_path
    if not root.is_dir():
        raise HTTPException(status_code=503, detail=f"知识库目录不存在: {root}")
    return root


_BAD_CHARS = set('<>:"|?*')


def _clean_rel(rel: str) -> str:
    """规范化相对路径，拒绝越界与非法字符。"""
    rel = (rel or "").replace("\\", "/").strip().strip("/")
    if not rel:
        return ""
    parts: List[str] = []
    for part in rel.split("/"):
        if part in ("", "."):
            continue
        if part == ".." or part.startswith("."):
            raise HTTPException(status_code=400, detail="非法路径")
        if any(ch in _BAD_CHARS for ch in part) or part != part.strip():
            raise HTTPException(status_code=400, detail=f"路径包含非法字符: {part}")
        parts.append(part)
    return "/".join(parts)


def _resolve(rel: str) -> Path:
    root = _root()
    clean = _clean_rel(rel)
    target = (root / clean).resolve() if clean else root
    if target != root and root not in target.parents:
        raise HTTPException(status_code=400, detail="路径越界")
    return target


def _rel_of(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def _size_text(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / 1024 / 1024:.2f} MB"


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _write_text(path: Path, content: str) -> int:
    data = content.encode("utf-8")
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="文件超过 5MB 上限")
    tmp = path.with_name(path.name + ".kb-tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    return path.stat().st_size


def _build_nodes(directory: Path, root: Path) -> List[dict]:
    nodes: List[dict] = []
    try:
        entries = list(os.scandir(directory))
    except OSError:
        return nodes

    for entry in entries:
        name = entry.name
        if name.startswith("."):
            continue
        try:
            is_dir = entry.is_dir(follow_symlinks=False)
        except OSError:
            continue
        item = Path(entry.path)

        if is_dir:
            if name in IGNORED_DIRS:
                continue
            children = _build_nodes(item, root)
            if not children:
                continue
            nodes.append({
                "name": name,
                "path": _rel_of(root, item),
                "type": "dir",
                "children": children,
            })
        else:
            if item.suffix.lower() not in READABLE_EXT:
                continue
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            nodes.append({
                "name": name,
                "path": _rel_of(root, item),
                "type": "file",
                "size": st.st_size,
                "mtime": st.st_mtime,
                "modified_at": _iso(st.st_mtime),
            })

    nodes.sort(key=lambda n: (n["type"] != "dir", n["name"].casefold()))
    return nodes


def _count_files(nodes: List[dict]) -> int:
    total = 0
    for n in nodes:
        if n["type"] == "dir":
            total += _count_files(n.get("children") or [])
        else:
            total += 1
    return total


# ==================== 请求模型 ====================

class FileWrite(BaseModel):
    path: str
    content: str
    # 打开文件时的 mtime；不一致说明本地文件已被外部修改，避免覆盖
    base_mtime: Optional[float] = None


class FileCreate(BaseModel):
    path: str
    content: str = ""


class FolderCreate(BaseModel):
    path: str


class RenameRequest(BaseModel):
    path: str
    new_path: str


# ==================== 接口 ====================

@router.get("/permissions")
def get_permissions(perm: dict = Depends(require_read)):
    """当前身份对知识库的权限（预留给未来多用户）。"""
    return perm


@router.get("/tree")
def get_tree(perm: dict = Depends(require_read)):
    """返回知识库文件树（仅 Markdown / 文本文件）。"""
    root = _root()
    tree = _build_nodes(root, root)
    return {
        "root": root.name,
        "root_path": str(root),
        "tree": tree,
        "file_count": _count_files(tree),
        "permissions": perm,
    }


@router.get("/file")
def read_file(path: str = Query(..., description="相对知识库根目录的路径"), perm: dict = Depends(require_read)):
    """读取单个文本文件。"""
    p = _resolve(path)
    if not p.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    if p.suffix.lower() not in READABLE_EXT:
        raise HTTPException(status_code=400, detail="仅支持 Markdown / 文本文件")

    st = p.stat()
    if st.st_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="文件超过 5MB，暂不支持在线编辑")

    return {
        "path": _rel_of(_root(), p),
        "name": p.name,
        "content": _read_text(p),
        "size": st.st_size,
        "size_text": _size_text(st.st_size),
        "mtime": st.st_mtime,
        "modified_at": _iso(st.st_mtime),
        "readonly": not perm["can_write"],
        "permissions": perm,
    }


@router.put("/file")
def write_file(data: FileWrite, perm: dict = Depends(require_write)):
    """保存文件内容（原子写入；base_mtime 不匹配时返回 409 防止覆盖外部修改）。"""
    p = _resolve(data.path)
    if p.suffix.lower() not in READABLE_EXT:
        raise HTTPException(status_code=400, detail="仅支持 Markdown / 文本文件")
    if not p.is_file():
        raise HTTPException(status_code=404, detail="文件不存在，请使用新建文件接口")

    if data.base_mtime is not None:
        current = p.stat().st_mtime
        if abs(current - data.base_mtime) > 1e-3:
            raise HTTPException(status_code=409, detail="文件已在外部被修改，请重新加载后再保存")

    size = _write_text(p, data.content)
    st = p.stat()
    return {
        "path": _rel_of(_root(), p),
        "size": size,
        "size_text": _size_text(size),
        "mtime": st.st_mtime,
        "modified_at": _iso(st.st_mtime),
    }


@router.post("/file", status_code=201)
def create_file(data: FileCreate, perm: dict = Depends(require_write)):
    """新建文本文件（无扩展名时自动补 .md）。"""
    p = _resolve(data.path)
    if p.suffix.lower() not in READABLE_EXT:
        p = p.with_name(p.name + ".md")
    if p.exists():
        raise HTTPException(status_code=409, detail="已存在同名文件或文件夹")
    if not p.parent.is_dir():
        raise HTTPException(status_code=404, detail="上级目录不存在")

    size = _write_text(p, data.content)
    st = p.stat()
    return {
        "path": _rel_of(_root(), p),
        "name": p.name,
        "size": size,
        "size_text": _size_text(size),
        "mtime": st.st_mtime,
        "modified_at": _iso(st.st_mtime),
    }


@router.post("/folder", status_code=201)
def create_folder(data: FolderCreate, perm: dict = Depends(require_write)):
    """新建文件夹（支持多级，父目录必须存在）。"""
    p = _resolve(data.path)
    if p.exists():
        raise HTTPException(status_code=409, detail="已存在同名文件或文件夹")
    if not p.parent.is_dir():
        raise HTTPException(status_code=404, detail="上级目录不存在")
    p.mkdir()
    return {"path": _rel_of(_root(), p), "type": "dir"}


@router.post("/rename")
def rename_item(data: RenameRequest, perm: dict = Depends(require_write)):
    """重命名 / 移动文件或文件夹。"""
    root = _root()
    src = _resolve(data.path)
    dst = _resolve(data.new_path)

    if src == root:
        raise HTTPException(status_code=400, detail="不能重命名知识库根目录")
    if not src.exists():
        raise HTTPException(status_code=404, detail="文件或文件夹不存在")
    if dst.exists():
        raise HTTPException(status_code=409, detail="目标名称已存在")
    if not dst.parent.is_dir():
        raise HTTPException(status_code=404, detail="目标上级目录不存在")
    if src.is_dir() and (dst == src or src in dst.parents):
        raise HTTPException(status_code=400, detail="不能移动到自身子目录")
    if any(part in IGNORED_DIRS for part in dst.relative_to(root).parts):
        raise HTTPException(status_code=400, detail="目标目录不可用")

    src.rename(dst)
    return {
        "path": _rel_of(root, dst),
        "old_path": data.path,
        "type": "dir" if dst.is_dir() else "file",
    }


@router.delete("/item")
def delete_item(
    path: str = Query(...),
    recursive: bool = Query(False, description="目录非空时必须显式传 true"),
    perm: dict = Depends(require_write),
):
    """删除文件或文件夹。"""
    if not perm["can_delete"]:
        raise HTTPException(status_code=403, detail="当前身份没有删除权限")

    p = _resolve(path)
    if p == _root():
        raise HTTPException(status_code=400, detail="不能删除知识库根目录")
    if not p.exists():
        raise HTTPException(status_code=404, detail="文件或文件夹不存在")

    if p.is_dir():
        if not recursive and any(p.iterdir()):
            raise HTTPException(status_code=400, detail="目录非空，需确认后递归删除")
        shutil.rmtree(p)
    else:
        p.unlink()
    return {"message": "已删除", "path": path}


@router.get("/stat")
def stat_item(path: str = Query(...), perm: dict = Depends(require_read)):
    """文件 / 文件夹属性。"""
    p = _resolve(path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="文件或文件夹不存在")

    st = p.stat()
    result = {
        "name": p.name or p.root,
        "path": _rel_of(_root(), p) if p != _root() else "",
        "type": "dir" if p.is_dir() else "file",
        "size": st.st_size,
        "size_text": _size_text(st.st_size),
        "created_at": _iso(st.st_ctime),
        "modified_at": _iso(st.st_mtime),
        "readonly": not perm["can_write"],
    }

    if p.is_file() and p.suffix.lower() in READABLE_EXT:
        try:
            text = _read_text(p)
            result["line_count"] = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            result["char_count"] = len(text)
        except OSError:
            pass
    return result


@router.get("/search")
def search(
    q: str = Query(..., min_length=1, description="文件名或正文关键字"),
    limit: int = Query(50, ge=1, le=200),
    perm: dict = Depends(require_read),
):
    """按文件名 / 正文内容搜索 Markdown 与文本文件。"""
    root = _root()
    needle = q.lower()
    results: List[dict] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in IGNORED_DIRS]
        for filename in filenames:
            if len(results) >= limit:
                break
            p = Path(dirpath) / filename
            if p.suffix.lower() not in READABLE_EXT:
                continue

            name_hit = needle in filename.lower()
            snippet = ""
            line = None
            try:
                text = _read_text(p)
            except OSError:
                continue

            idx = text.lower().find(needle)
            if idx >= 0:
                line = text.count("\n", 0, idx) + 1
                start = max(0, idx - 40)
                end = min(len(text), idx + len(q) + 60)
                snippet = text[start:end].replace("\r", "").replace("\n", " ").strip()

            if not name_hit and idx < 0:
                continue

            results.append({
                "path": _rel_of(root, p),
                "name": filename,
                "line": line,
                "snippet": snippet,
                "name_match": name_hit,
            })
        if len(results) >= limit:
            break

    return {"query": q, "total": len(results), "results": results}


@router.get("/raw")
def raw_file(path: str = Query(...), perm: dict = Depends(require_read)):
    """提供 Markdown 中引用的图片 / PDF / 文本资源。"""
    p = _resolve(path)
    if not p.is_file():
        raise HTTPException(status_code=404, detail="资源不存在")
    if p.suffix.lower() not in STATIC_EXT:
        raise HTTPException(status_code=400, detail="该类型资源不允许访问")
    media_type = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return FileResponse(p, media_type=media_type)
