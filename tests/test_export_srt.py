"""AC1/AC2：srt 每条切片单独一个字幕文件打包 zip，时间码从 0 起并单调递增。"""
from __future__ import annotations

import json
import zipfile
from io import BytesIO

from tests.support import create_project, parse_srt


def _export_srt(client, session_factory) -> tuple[bytes, str]:
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'srt'},
        headers={'X-Operator': 'qa-srt'},
    )
    assert response.status_code == 200, response.text
    return response.content, response.headers['x-export-filename']


def test_srt_archive_contains_one_file_per_slice(client, session_factory):
    content, filename = _export_srt(client, session_factory)
    assert filename.endswith('.zip')
    with zipfile.ZipFile(BytesIO(content)) as archive:
        names = sorted(name for name in archive.namelist() if name.endswith('.srt'))
        manifest = json.loads(archive.read('manifest.json').decode('utf-8'))
    assert names == ['slice-01.srt', 'slice-02.srt']
    assert manifest['format'] == 'srt'
    assert manifest['timecode_origin'] == '00:00:00,000'
    assert [item['cue_count'] for item in manifest['slices']] == [2, 2]
    assert [item['file'] for item in manifest['slices']] == names


def test_srt_timecodes_start_at_zero_and_increase(client, session_factory):
    content, _ = _export_srt(client, session_factory)
    with zipfile.ZipFile(BytesIO(content)) as archive:
        first = parse_srt(archive.read('slice-01.srt').decode('utf-8'))
        second = parse_srt(archive.read('slice-02.srt').decode('utf-8'))

    # 第二条切片原始起点是 640000ms，重定基后仍从 00:00:00,000 开始
    assert second[0]['start_text'] == '00:00:00,000'
    assert first[0]['start_text'] == '00:00:00,000'
    for cues in (first, second):
        assert [cue['index'] for cue in cues] == ['1', '2']
        for previous, current in zip(cues, cues[1:]):
            assert current['start_ms'] >= previous['end_ms']
        for cue in cues:
            assert cue['end_ms'] > cue['start_ms']
    assert first[1]['start_ms'] == 4_200
    assert second[0]['text'] == '画像先固定六个字段。'
    assert second[0]['end_ms'] == 17_500 - 9_000


def test_srt_format_is_strict(client, session_factory):
    content, _ = _export_srt(client, session_factory)
    with zipfile.ZipFile(BytesIO(content)) as archive:
        text = archive.read('slice-01.srt').decode('utf-8')
    lines = text.split('\n')
    assert lines[0] == '1'
    assert lines[1] == '00:00:00,000 --> 00:00:04,200'
    assert lines[2] == '欢迎回到节目，我是主持人。'
    assert lines[3] == ''
