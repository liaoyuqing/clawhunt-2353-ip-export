"""GET /api/ip/projects/{id}/export：IP 发布稿导出。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import IpChapter, IpOutput, IpProject, IpSlice
from app.services.audit import record_export
from app.services.context import ExportContext
from app.services.export_gate import unmet_requirements
from app.services.exporter import render_export
from app.services.markers import find_markers

router = APIRouter(prefix='/api/ip/projects', tags=['ip-export'])


class ExportFormat(str, Enum):
    """导出格式；非法取值由 FastAPI 直接返回 422。"""

    md = 'md'
    docx = 'docx'
    srt = 'srt'


def get_session(request: Request):
    """每个请求一个 SQLAlchemy 会话。"""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def resolve_operator(operator: str | None) -> str:
    """操作人来自 X-Operator 头（鉴权由网关负责，本服务只落审计）。"""
    cleaned = (operator or '').strip()
    if not cleaned:
        return 'system'
    if len(cleaned) > 64:
        raise HTTPException(
            status_code=422,
            detail={'code': 'invalid_operator', 'message': 'X-Operator 最长 64 个字符'},
        )
    return cleaned


def load_project(session: Session, project_id: uuid.UUID) -> IpProject:
    """取项目，软删除视同不存在。"""
    project = session.get(IpProject, project_id)
    if project is None or project.deleted_at is not None:
        raise HTTPException(
            status_code=404,
            detail={
                'code': 'project_not_found',
                'message': '项目不存在或已删除',
                'project_id': str(project_id),
            },
        )
    return project


@router.get(
    '/{project_id}/export',
    response_class=Response,
    summary='导出 IP 发布稿（md / docx / srt）',
    responses={
        404: {'description': '项目不存在或已删除'},
        409: {'description': '存在未通过审核或嘉宾未确认的产出'},
        422: {'description': '格式非法或内容残留脱敏标记'},
    },
)
def export_project(
    project_id: uuid.UUID,
    request: Request,
    format: ExportFormat = Query(..., description='导出格式：md / docx / srt'),
    session: Session = Depends(get_session),
    operator: str | None = Header(default=None, alias='X-Operator'),
) -> Response:
    """按格式导出一次发布稿，并写审计日志。"""
    settings = request.app.state.settings
    operator_name = resolve_operator(operator)
    project = load_project(session, project_id)

    outputs = list(
        session.scalars(
            select(IpOutput)
            .where(IpOutput.project_id == project_id, IpOutput.deleted_at.is_(None))
            .order_by(IpOutput.kind, IpOutput.seq)
        )
    )
    chapters = list(
        session.scalars(
            select(IpChapter)
            .where(IpChapter.project_id == project_id, IpChapter.deleted_at.is_(None))
            .order_by(IpChapter.seq)
        )
    )
    slices = list(
        session.scalars(
            select(IpSlice)
            .where(IpSlice.project_id == project_id, IpSlice.deleted_at.is_(None))
            .order_by(IpSlice.seq)
            .options(selectinload(IpSlice.lines))
        )
    )

    unmet = unmet_requirements(outputs)
    if unmet:
        raise HTTPException(
            status_code=409,
            detail={
                'code': 'export_gate_failed',
                'message': '存在未通过审核或嘉宾未确认的产出，导出被拒绝',
                'project_id': str(project_id),
                'unmet': unmet,
            },
        )

    exported_at = datetime.now(timezone.utc)
    context = ExportContext(
        project=project,
        outputs=outputs,
        chapters=chapters,
        slices=slices,
        exported_at=exported_at,
        export_format=format.value,
        timezone_name=settings.export_timezone,
    )

    markers = find_markers(context)
    if markers:
        raise HTTPException(
            status_code=422,
            detail={
                'code': 'masked_marker_found',
                'message': '导出内容残留脱敏标记，请替换为真实文本后再导出',
                'project_id': str(project_id),
                'matches': markers,
            },
        )

    payload = render_export(context, template_path=settings.docx_template_path)
    audit = record_export(
        session,
        project=project,
        operator=operator_name,
        export_format=format.value,
        filename=payload.filename,
        content=payload.content,
        exported_at=exported_at,
        settings=settings,
        redis_client=request.app.state.redis,
    )

    return Response(
        content=payload.content,
        media_type=payload.media_type,
        headers={
            'Content-Disposition': f'attachment; filename={payload.filename}',
            'X-Export-Filename': payload.filename,
            'X-Export-Audit-Id': str(audit.id),
        },
    )
