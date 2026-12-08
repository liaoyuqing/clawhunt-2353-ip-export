"""测试辅助：虚构项目构造器与 SRT 解析。"""
from __future__ import annotations

import re
import uuid

from sqlalchemy.orm import Session

from app.models import IpChapter, IpOutput, IpProject, IpSlice, IpSliceLine

ORG_ID = uuid.UUID('6f1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d')
SITE_ID = uuid.UUID('5e0a1b2c-3d4e-4f5a-9b6c-7d8e9f0a1b2c')

TIMECODE = re.compile(r'^(\d{2}):(\d{2}):(\d{2}),(\d{3})$')
CUE_LINE = re.compile(r'^(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})$')

DEFAULT_CHAPTERS = [(1, '开场：这期聊什么', 0), (2, '会员画像怎么沉淀', 640_000)]

DEFAULT_OUTPUTS = [
    {'kind': 'key_point', 'seq': 1, 'text': '要点一：会员续费来自线索，而不是工位价格。'},
    {'kind': 'key_point', 'seq': 2, 'text': '要点二：服务记录要先结构化，才能做匹配。'},
    {
        'kind': 'quote',
        'seq': 1,
        'text': '会员空间卖的不是面积，是会员之间可被反复调用的关系。',
        'speaker': '嘉宾甲',
        'at_ms': 372_000,
    },
]

DEFAULT_SLICES = [
    {
        'seq': 1,
        'title': '开场：这期聊什么',
        'start_ms': 0,
        'end_ms': 152_000,
        'lines': [
            (0, 4_200, '欢迎回到节目，我是主持人。'),
            (4_200, 12_800, '这一期聊聊会员服务怎么从场地走向连接。'),
        ],
    },
    {
        'seq': 2,
        'title': '会员画像怎么沉淀',
        'start_ms': 640_000,
        'end_ms': 720_000,
        'lines': [
            (9_000, 17_500, '画像先固定六个字段。'),
            (40_000, 52_000, '字段固定之后，撮合才能变成一次查询。'),
        ],
    },
]


def create_project(
    session: Session,
    *,
    title: str = '测试项目：会员空间主理人访谈',
    summary: str = '这是测试用简介，只包含虚构内容。',
    guest_intro: str = '嘉宾甲（虚构人物），负责虚构园区的会员运营。',
    outputs: list[dict] | None = None,
    chapters: list[tuple] | None = None,
    slices: list[dict] | None = None,
) -> IpProject:
    """写入一个虚构项目及其产出、章节、切片，返回项目。"""
    project = IpProject(
        org_id=ORG_ID,
        site_id=SITE_ID,
        created_by='pytest',
        title=title,
        summary=summary,
        guest_intro=guest_intro,
    )
    session.add(project)
    session.flush()

    for seq, chapter_title, start_ms in (DEFAULT_CHAPTERS if chapters is None else chapters):
        session.add(
            IpChapter(
                org_id=ORG_ID,
                site_id=SITE_ID,
                created_by='pytest',
                project_id=project.id,
                seq=seq,
                title=chapter_title,
                start_ms=start_ms,
            )
        )

    for spec in (DEFAULT_OUTPUTS if outputs is None else outputs):
        session.add(
            IpOutput(
                org_id=ORG_ID,
                site_id=SITE_ID,
                created_by='pytest',
                project_id=project.id,
                kind=spec['kind'],
                seq=spec['seq'],
                text=spec['text'],
                speaker=spec.get('speaker'),
                at_ms=spec.get('at_ms'),
                review_status=spec.get('review_status', 'approved'),
                guest_confirmed=spec.get('guest_confirmed', True),
            )
        )

    for slice_spec in (DEFAULT_SLICES if slices is None else slices):
        slice_item = IpSlice(
            org_id=ORG_ID,
            site_id=SITE_ID,
            created_by='pytest',
            project_id=project.id,
            seq=slice_spec['seq'],
            title=slice_spec['title'],
            start_ms=slice_spec['start_ms'],
            end_ms=slice_spec['end_ms'],
        )
        session.add(slice_item)
        session.flush()
        for line_seq, (offset_start, offset_end, text) in enumerate(slice_spec['lines'], start=1):
            session.add(
                IpSliceLine(
                    org_id=ORG_ID,
                    site_id=SITE_ID,
                    created_by='pytest',
                    slice_id=slice_item.id,
                    seq=line_seq,
                    start_ms=slice_spec['start_ms'] + offset_start,
                    end_ms=slice_spec['start_ms'] + offset_end,
                    text=text,
                )
            )
    session.commit()
    session.refresh(project)
    return project


def to_milliseconds(value: str) -> int:
    match = TIMECODE.match(value)
    assert match, f'非法时间码: {value}'
    hours, minutes, seconds, millis = (int(part) for part in match.groups())
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def parse_srt(text: str) -> list[dict]:
    cues = []
    blocks = [block for block in text.replace('\r\n', '\n').strip().split('\n\n') if block.strip()]
    for block in blocks:
        lines = block.split('\n')
        timing = CUE_LINE.match(lines[1].strip())
        assert timing, f'时间码行非法: {lines[1]!r}'
        cues.append(
            {
                'index': lines[0].strip(),
                'start_ms': to_milliseconds(timing.group(1)),
                'end_ms': to_milliseconds(timing.group(2)),
                'start_text': timing.group(1),
                'end_text': timing.group(2),
                'text': '\n'.join(lines[2:]).strip(),
            }
        )
    return cues
