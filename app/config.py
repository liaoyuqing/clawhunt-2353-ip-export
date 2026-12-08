"""应用配置：全部来自环境变量（统一技术约定：配置与密钥只从环境变量读取）。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DEFAULT_DOCX_TEMPLATE = APP_DIR / "templates" / "ip_export.docx"
DEFAULT_AUDIT_STREAM_KEY = "ip:export:audit"


class ConfigError(RuntimeError):
    """缺少必需的环境变量。"""


@dataclass(frozen=True)
class Settings:
    """运行参数。所有字段都能用环境变量覆盖，默认值只用于本地开发。"""

    database_url: str
    redis_url: str | None = None
    audit_stream_key: str = DEFAULT_AUDIT_STREAM_KEY
    audit_stream_max: int = 500
    docx_template_path: str = str(DEFAULT_DOCX_TEMPLATE)
    export_timezone: str = "Asia/Shanghai"
    redis_timeout_seconds: float = 0.5

    @classmethod
    def from_env(cls) -> "Settings":
        database_url = (os.environ.get("DATABASE_URL") or "").strip()
        if not database_url:
            raise ConfigError(
                "环境变量 DATABASE_URL 未设置，例如 "
                "postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME"
            )
        return cls(
            database_url=database_url,
            redis_url=(os.environ.get("REDIS_URL") or "").strip() or None,
            audit_stream_key=os.environ.get("AUDIT_STREAM_KEY", DEFAULT_AUDIT_STREAM_KEY),
            audit_stream_max=int(os.environ.get("AUDIT_STREAM_MAX", "500")),
            docx_template_path=os.environ.get("DOCX_TEMPLATE_PATH", str(DEFAULT_DOCX_TEMPLATE)),
            export_timezone=os.environ.get("EXPORT_TIMEZONE", "Asia/Shanghai"),
            redis_timeout_seconds=float(os.environ.get("REDIS_TIMEOUT_SECONDS", "0.5")),
        )
