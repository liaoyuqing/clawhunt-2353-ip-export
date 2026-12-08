"""AC4：导出内容残留 [PHONE_1] 之类脱敏标记时返回 422。"""
from __future__ import annotations

import pytest

from tests.support import DEFAULT_OUTPUTS, create_project


def test_marker_in_quote_returns_422(client, session_factory):
    outputs = [dict(item) for item in DEFAULT_OUTPUTS]
    outputs.append(
        {
            'kind': 'quote',
            'seq': 2,
            'text': '报名请联系 [PHONE_1] 预约席位。',
            'speaker': '嘉宾甲',
            'at_ms': 480_000,
        }
    )
    session = session_factory()
    project = create_project(session, outputs=outputs)
    project_id = project.id
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'docx'},
        headers={'X-Operator': 'qa-marker'},
    )

    assert response.status_code == 422, response.text
    detail = response.json()['detail']
    assert detail['code'] == 'masked_marker_found'
    assert {item['marker'] for item in detail['matches']} == {'[PHONE_1]'}
    assert detail['matches'][0]['field'].startswith('outputs[')


@pytest.mark.parametrize(
    'marker', ['[PHONE_1]', '[EMAIL_2]', '[ID_CARD_1]', '[BANK_ACCOUNT_1]']
)
def test_marker_in_slice_subtitle_returns_422(client, session_factory, marker):
    slices = [
        {
            'seq': 1,
            'title': '开场',
            'start_ms': 0,
            'end_ms': 60_000,
            'lines': [(0, 4_000, '欢迎回到节目。'), (4_000, 9_000, f'联系方式 {marker} 稍后放出。')],
        }
    ]
    session = session_factory()
    project = create_project(session, slices=slices)
    project_id = project.id
    session.close()

    response = client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'srt'})
    assert response.status_code == 422, response.text
    matches = response.json()['detail']['matches']
    assert marker in {item['marker'] for item in matches}
    assert any(item['field'].endswith('.text') and item['field'].startswith('slices[') for item in matches)


def test_marker_in_project_title_returns_422(client, session_factory):
    session = session_factory()
    project = create_project(session, title='测试项目 [PHONE_1] 标题')
    project_id = project.id
    session.close()
    response = client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'md'})
    assert response.status_code == 422
    assert response.json()['detail']['matches'][0]['field'] == 'project.title'


def test_clean_project_exports_successfully(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    assert client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'md'}).status_code == 200
