"""
日志查询 API 路由
支持：读取日志文件、按级别/关键字过滤、分页
"""
import os
from typing import Optional
from fastapi import APIRouter, Query
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()


@router.get("/logs")
async def get_logs(
    level: Optional[str] = Query(None, description="过滤日志级别 (INFO/WARNING/ERROR)"),
    keyword: Optional[str] = Query(None, description="关键字搜索"),
    limit: int = Query(50, description="返回条数", ge=1, le=500),
    offset: int = Query(0, description="偏移", ge=0),
):
    """读取应用日志"""
    log_file = os.getenv("LOG_FILE", "./logs/app.log")

    if not os.path.exists(log_file):
        return {"logs": [], "total": 0, "file": log_file, "message": "日志文件不存在"}

    try:
        with open(log_file, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception as e:
        return {"logs": [], "total": 0, "file": log_file, "error": str(e)}

    # 反转：最新的在前
    lines.reverse()

    # 过滤级别
    if level:
        level = level.upper()
        lines = [l for l in lines if f" - {level} - " in l]

    # 过滤关键字
    if keyword:
        lines = [l for l in lines if keyword.lower() in l.lower()]

    total = len(lines)
    page = lines[offset : offset + limit]

    # 解析为结构化格式
    parsed = []
    for line in page:
        parts = line.strip().split(" - ", 3)
        if len(parts) >= 4:
            parsed.append({
                "timestamp": parts[0],
                "module": parts[1],
                "level": parts[2],
                "message": parts[3],
                "raw": line.strip(),
            })
        else:
            parsed.append({"raw": line.strip()})

    return {
        "logs": parsed,
        "total": total,
        "offset": offset,
        "limit": limit,
        "file": os.path.basename(log_file),
    }


@router.get("/logs/levels")
async def get_log_levels():
    """获取日志级别分布"""
    log_file = os.getenv("LOG_FILE", "./logs/app.log")
    counts = {"INFO": 0, "WARNING": 0, "ERROR": 0, "DEBUG": 0, "CRITICAL": 0}

    if not os.path.exists(log_file):
        return counts

    try:
        with open(log_file, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                for lvl in counts:
                    if f" - {lvl} - " in line:
                        counts[lvl] += 1
                        break
    except:
        pass

    return counts
