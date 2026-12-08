"""导出审计：PostgreSQL 权威落库，Redis 列表做实时镜像（镜像失败不影响导出）。"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime

from redis import Redis
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import IpExportAudit, IpProject

logger = logging.getLogger(__name__)


def record_export(
    session: Session,
    *,
    project: IpProject,
    operator: str,
    export_format: str,
    filename: str,
    content: bytes,
    exported_at: datetime,
    settings: Settings,
    redis_client: Redis | None,
) -> IpExportAudit:
    """写一条导出审计：操作人、时间、格式、文件名、字节数与 sha256。"""
    audit = IpExportAudit(
        org_id=project.org_id,
        site_id=project.site_id,
        created_by=operator,
        project_id=project.id,
        operator=operator,
        export_format=export_format,
        filename=filename,
        byte_size=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        exported_at=exported_at,
    )
    session.add(audit)
    session.commit()
    session.refresh(audit)
    publish_audit_event(redis_client, settings, audit)
    return audit


def publish_audit_event(redis_client: Redis | None, settings: Settings, audit: IpExportAudit) -> bool:
    """把审计事件推送到 Redis 列表（LPUSH + LTRIM），供运营看板实时消费。"""
    if redis_client is None:
        return False
    payload = json.dumps(
        {
            'audit_id': str(audit.id),
            'project_id': str(audit.project_id),
            'operator': audit.operator,
            'format': audit.export_format,
            'filename': audit.filename,
            'byte_size': audit.byte_size,
            'sha256': audit.sha256,
            'exported_at': audit.exported_at.isoformat(),
        },
        ensure_ascii=False,
    )
    try:
        pipeline = redis_client.pipeline()
        pipeline.lpush(settings.audit_stream_key, payload)
        pipeline.ltrim(settings.audit_stream_key, 0, max(0, settings.audit_stream_max - 1))
        pipeline.execute()
        return True
    except Exception as exc:  # noqa: BLE001 - 镜像失败不能影响导出主流程
        logger.warning('审计事件镜像到 Redis 失败（PG 已落库）: %s', exc)
        return False
