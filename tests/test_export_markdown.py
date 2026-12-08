"""AC1：Markdown 导出成功，且包含标题、简介、嘉宾介绍、本期要点、章节时间轴、入选金句。"""
from __future__ import annotations

import re

from tests.support import create_project


def test_markdown_export_contains_all_sections(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id, short_id = project.id, project.id.hex[:8]
    session.close()

    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'md'},
        headers={'X-Operator': 'qa-markdown'},
    )

    assert response.status_code == 200, response.text
    assert response.headers['content-type'].startswith('text/markdown')
    filename = response.headers['x-export-filename']
    assert re.fullmatch(rf'ip-{short_id}-\d{{8}}\.md', filename), filename

    text = response.content.decode('utf-8')
    assert text.startswith('# 测试项目：会员空间主理人访谈')
    for heading in ('## 简介', '## 嘉宾介绍', '## 本期要点', '## 章节时间轴', '## 入选金句'):
        assert heading in text
    assert '要点一：会员续费来自线索' in text
    assert '| 1 | 00:00 | 开场：这期聊什么 |' in text
    assert '| 2 | 10:40 | 会员画像怎么沉淀 |' in text
    assert '会员空间卖的不是面积' in text
    assert '—— 嘉宾甲 · 06:12' in text


def test_markdown_export_is_anonymous_readable_utf8(client, session_factory):
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    response = client.get(f'/api/ip/projects/{project_id}/export', params={'format': 'md'})
    assert response.status_code == 200
    text = response.content.decode('utf-8')
    assert '[PHONE' not in text
    assert text.endswith('\n')
