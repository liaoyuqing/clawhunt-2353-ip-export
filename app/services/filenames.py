"""导出文件名：ip-{项目短ID}-{yyyyMMdd}.{ext}。"""
from __future__ import annotations

from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

FILE_EXTENSIONS = {"md": "md", "docx": "docx", "srt": "zip"}


def project_short_id(project_id: UUID) -> str:
    """项目短 ID：UUID 十六进制前 8 位。"""
    return project_id.hex[:8].lower()


def export_filename(
    project_id: UUID, export_format: str, exported_at: datetime, timezone_name: str
) -> str:
    """按导出时刻的本地日期生成文件名；srt 打包为 zip，故扩展名为 zip。"""
    local_time = exported_at.astimezone(ZoneInfo(timezone_name))
    extension = FILE_EXTENSIONS[export_format]
    return f"ip-{project_short_id(project_id)}-{local_time:%Y%m%d}.{extension}"
