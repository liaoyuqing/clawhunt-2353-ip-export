"""审计日志、文件名规则与错误码。"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.models import IpExportAudit
from app.services.filenames import export_filename, project_short_id
from tests.support import create_project


def test_export_writes_audit_log(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'md'},
        headers={'X-Operator': 'qa-audit-01'},
    )
    assert response.status_code == 200

    check = session_factory()
    rows = list(check.scalars(select(IpExportAudit)))
    check.close()
    assert len(rows) == 1
    audit = rows[0]
    assert audit.operator == 'qa-audit-01'
    assert audit.export_format == 'md'
    assert audit.filename == response.headers['x-export-filename']
    assert str(audit.id) == response.headers['x-export-audit-id']
    assert audit.byte_size == len(response.content)
    assert audit.sha256 == hashlib.sha256(response.content).hexdigest()
    assert audit.exported_at.tzinfo is not None


def test_audit_records_operator_per_format(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    for export_format, operator in (('md', 'qa-md'), ('docx', 'qa-docx'), ('srt', 'qa-srt')):
        response = client.get(
            f'/api/ip/projects/{project_id}/export',
            params={'format': export_format},
            headers={'X-Operator': operator},
        )
        assert response.status_code == 200, response.text
    check = session_factory()
    rows = list(check.scalars(select(IpExportAudit).order_by(IpExportAudit.exported_at)))
    check.close()
    assert [(row.export_format, row.operator) for row in rows] == [
        ('md', 'qa-md'),
        ('docx', 'qa-docx'),
        ('srt', 'qa-srt'),
    ]


def test_audit_mirrors_to_redis(client, app):
    redis_client = app.state.redis
    if redis_client is None:
        pytest.skip('未配置 REDIS_URL')
    try:
        redis_client.ping()
    except Exception:  # noqa: BLE001 - 环境没有 Redis 时跳过镜像断言
        pytest.skip('Redis 不可用')
    key = app.state.settings.audit_stream_key
    redis_client.delete(key)

    session = app.state.session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'srt'},
        headers={'X-Operator': 'qa-redis'},
    )
    assert response.status_code == 200
    entries = redis_client.lrange(key, 0, -1)
    redis_client.delete(key)
    assert len(entries) == 1
    event = json.loads(entries[0])
    assert event['operator'] == 'qa-redis'
    assert event['format'] == 'srt'
    assert event['filename'] == response.headers['x-export-filename']
    assert event['audit_id'] == response.headers['x-export-audit-id']


def test_unknown_project_returns_404(client):
    response = client.get(f'/api/ip/projects/{uuid.uuid4()}/export', params={'format': 'md'})
    assert response.status_code == 404
    assert response.json()['detail']['code'] == 'project_not_found'


def test_invalid_format_returns_422(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    response = client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'pdf'})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'][-1] == 'format'


def test_export_filename_uses_short_id_and_local_date():
    project_id = uuid.UUID('0f2b7c1e-5d4a-4c3b-9d61-2f7a8b1c4e50')
    assert project_short_id(project_id) == '0f2b7c1e'
    moment = datetime(2026, 12, 8, 1, 30, tzinfo=timezone.utc)
    assert export_filename(project_id, 'md', moment, 'Asia/Shanghai') == 'ip-0f2b7c1e-20261208.md'
    assert export_filename(project_id, 'docx', moment, 'Asia/Shanghai') == 'ip-0f2b7c1e-20261208.docx'
    assert export_filename(project_id, 'srt', moment, 'Asia/Shanghai') == 'ip-0f2b7c1e-20261208.zip'
    # UTC 前一日的晚间，在 Asia/Shanghai 已是次日
    late = datetime(2026, 12, 7, 20, 0, tzinfo=timezone.utc)
    assert export_filename(project_id, 'md', late, 'Asia/Shanghai') == 'ip-0f2b7c1e-20261208.md'


def test_healthz_reports_database(client):
    response = client.get('/healthz')
    assert response.status_code == 200
    body = response.json()
    assert body['database'] == 'ok'
    assert body['status'] == 'ok'
