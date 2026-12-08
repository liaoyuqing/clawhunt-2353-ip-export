"""AC3：存在未 approved（或嘉宾未确认）的产出时返回 409 并列出未满足项。"""
from __future__ import annotations

import pytest

from tests.support import DEFAULT_OUTPUTS, create_project

FORMATS = ('md', 'docx', 'srt')


def _outputs_with(**overrides) -> list[dict]:
    outputs = [dict(item) for item in DEFAULT_OUTPUTS]
    outputs.append(
        {
            'kind': 'key_point',
            'seq': 3,
            'text': '要点三：待审核的要点。',
            'review_status': 'pending',
            'guest_confirmed': True,
        }
    )
    outputs[-1].update(overrides)
    return outputs


@pytest.mark.parametrize('export_format', FORMATS)
def test_pending_output_returns_409(client, session_factory, export_format):
    session = session_factory()
    project = create_project(session, outputs=_outputs_with())
    project_id = project.id
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': export_format},
        headers={'X-Operator': 'qa-gate'},
    )

    assert response.status_code == 409, response.text
    detail = response.json()['detail']
    assert detail['code'] == 'export_gate_failed'
    assert len(detail['unmet']) == 1
    unmet = detail['unmet'][0]
    assert unmet['kind'] == 'key_point'
    assert unmet['review_status'] == 'pending'
    assert unmet['guest_confirmed'] is True
    assert unmet['reasons'] == ['review_status=pending']


def test_guest_not_confirmed_returns_409(client, session_factory):
    session = session_factory()
    project = create_project(session, outputs=_outputs_with(review_status='approved', guest_confirmed=False))
    project_id = project.id
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'md'},
    )
    assert response.status_code == 409
    unmet = response.json()['detail']['unmet'][0]
    assert unmet['guest_confirmed'] is False
    assert unmet['reasons'] == ['guest_confirmed=false']


def test_gate_lists_every_unmet_output(client, session_factory):
    outputs = [dict(item) for item in DEFAULT_OUTPUTS]
    outputs.append({'kind': 'quote', 'seq': 2, 'text': '未确认的金句。', 'guest_confirmed': False, 'review_status': 'approved'})
    outputs.append({'kind': 'quote', 'seq': 3, 'text': '被驳回的金句。', 'guest_confirmed': True, 'review_status': 'rejected'})
    session = session_factory()
    project = create_project(session, outputs=outputs)
    project_id = project.id
    session.close()

    detail = client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'md'}).json()['detail']
    assert [item['review_status'] for item in detail['unmet']] == ['approved', 'rejected']
    assert detail['unmet'][0]['reasons'] == ['guest_confirmed=false']
    assert detail['unmet'][1]['reasons'] == ['review_status=rejected']


def test_blocked_export_writes_no_audit_row(client, session_factory):
    from sqlalchemy import func, select

    from app.models import IpExportAudit

    session = session_factory()
    project = create_project(session, outputs=_outputs_with())
    project_id = project.id
    session.close()
    client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'md'})
    check = session_factory()
    assert check.scalar(select(func.count()).select_from(IpExportAudit)) == 0
    check.close()
