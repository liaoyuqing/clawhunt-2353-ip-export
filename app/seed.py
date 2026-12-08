"""虚构演示数据：样例文件、接口测试与本地演示共用，全部为虚构人物与项目。"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models import IpChapter, IpOutput, IpProject, IpSlice, IpSliceLine

DEMO_PROJECT_ID = uuid.UUID('0f2b7c1e-5d4a-4c3b-9d61-2f7a8b1c4e50')
DEMO_ORG_ID = uuid.UUID('7c1d2e3f-4a5b-4c6d-8e9f-0a1b2c3d4e5f')
DEMO_SITE_ID = uuid.UUID('8d2e3f4a-5b6c-4d7e-9f0a-1b2c3d4e5f60')

DEMO_TITLE = '会员空间主理人访谈 · 第 12 期：会员服务从场地走向连接'
DEMO_SUMMARY = (
    '本期邀请一位虚构的产业园会员运营负责人，聊会员企业从入驻到续费的全过程：'
    '服务记录怎么变成会员画像，画像怎么支撑资源对接，撮合之后又由谁跟进。'
    '节目里给出的做法都来自虚构案例，仅用于演示导出链路。'
)
DEMO_GUEST_INTRO = (
    '陈亦舟（虚构人物），某虚构产业园会员运营负责人，负责 120 家会员企业的服务设计与续费；'
    '此前在一家虚构的联合办公品牌做了三年社群运营，习惯用表格和看板管理会员关系。'
)

DEMO_CHAPTERS = [
    (1, '开场：这期聊什么', 0, '主持人介绍本期的三个问题。'),
    (2, '从「场地运营」到「资源连接」', 180_000, '会员续费的真实动因。'),
    (3, '会员画像怎么沉淀', 640_000, '服务记录结构化的最小字段集。'),
    (4, '撮合之后谁来跟进', 1_180_000, '商机流转的跟进 SLA。'),
    (5, '快问快答与本期小结', 1_620_000, '三个可以下周就做的动作。'),
]

DEMO_KEY_POINTS = [
    '会员续费的关键不是工位价格，而是会员能否在空间里稳定拿到客户线索。',
    '把服务记录结构化成会员画像字段，是资源对接能自动匹配的前提。',
    '商机流转要有明确的跟进 SLA，否则撮合记录三个月后就会失效。',
]

DEMO_QUOTES = [
    ('会员空间卖的不是面积，是会员之间可被反复调用的关系。', '陈亦舟', 372_000),
    ('没有跟进动作的撮合，等于没发生。', '陈亦舟', 1_250_000),
]

DEMO_SLICES = [
    {
        'seq': 1,
        'title': '开场：这期聊什么',
        'start_ms': 0,
        'end_ms': 152_000,
        'lines': [
            (0, 4_200, '欢迎回到《会员空间主理人访谈》，我是主持人周予安。'),
            (4_200, 12_800, '这一期请到陈亦舟，聊聊会员服务怎么从场地走向连接。'),
            (12_800, 24_500, '我们会聊三个问题：画像、撮合，以及撮合之后的跟进。'),
            (96_000, 112_000, '先请亦舟做个自我介绍。'),
        ],
    },
    {
        'seq': 2,
        'title': '从「场地运营」到「资源连接」',
        'start_ms': 640_000,
        'end_ms': 812_000,
        'lines': [
            (8_400, 15_200, '我们一开始只是租场地，会员续费要靠一遍遍谈价格。'),
            (15_200, 26_000, '后来发现会员真正想要的是同行的客户线索。'),
            (62_000, 78_000, '于是我们把服务记录都留了下来，先解决有没有的问题。'),
            (120_000, 138_000, '这一步不需要新系统，一张表就能开始。'),
        ],
    },
    {
        'seq': 3,
        'title': '会员画像怎么沉淀',
        'start_ms': 1_180_000,
        'end_ms': 1_340_000,
        'lines': [
            (12_000, 21_000, '画像不用一开始就做得很细，先固定六个字段。'),
            (21_000, 39_500, '行业、主营产品、目标客户、可提供的资源、需要的资源、决策人。'),
            (88_000, 104_000, '字段固定之后，撮合才能变成一次查询，而不是一次回忆。'),
        ],
    },
    {
        'seq': 4,
        'title': '撮合之后谁来跟进',
        'start_ms': 1_620_000,
        'end_ms': 1_712_000,
        'lines': [
            (6_000, 14_000, '每次撮合都要指定一个跟进人，写清下次联系时间。'),
            (46_000, 58_000, '没有跟进动作的撮合，等于没发生。'),
        ],
    },
]


def seed_demo(session: Session, *, reset: bool = True) -> IpProject:
    """写入（或复用）虚构演示项目；reset=True 时先删掉旧数据。"""
    if reset:
        existing = session.get(IpProject, DEMO_PROJECT_ID)
        if existing is not None:
            session.delete(existing)
            session.commit()
    project = IpProject(
        id=DEMO_PROJECT_ID,
        org_id=DEMO_ORG_ID,
        site_id=DEMO_SITE_ID,
        created_by='seed',
        title=DEMO_TITLE,
        summary=DEMO_SUMMARY,
        guest_intro=DEMO_GUEST_INTRO,
    )
    session.add(project)
    session.flush()

    for seq, title, start_ms, summary in DEMO_CHAPTERS:
        session.add(
            IpChapter(
                org_id=DEMO_ORG_ID,
                site_id=DEMO_SITE_ID,
                created_by='seed',
                project_id=project.id,
                seq=seq,
                title=title,
                start_ms=start_ms,
                summary=summary,
            )
        )

    for index, text in enumerate(DEMO_KEY_POINTS, start=1):
        session.add(
            IpOutput(
                org_id=DEMO_ORG_ID,
                site_id=DEMO_SITE_ID,
                created_by='seed',
                project_id=project.id,
                kind='key_point',
                seq=index,
                text=text,
                review_status='approved',
                guest_confirmed=True,
            )
        )

    for index, (text, speaker, at_ms) in enumerate(DEMO_QUOTES, start=1):
        session.add(
            IpOutput(
                org_id=DEMO_ORG_ID,
                site_id=DEMO_SITE_ID,
                created_by='seed',
                project_id=project.id,
                kind='quote',
                seq=index,
                text=text,
                speaker=speaker,
                at_ms=at_ms,
                review_status='approved',
                guest_confirmed=True,
            )
        )

    for slice_data in DEMO_SLICES:
        slice_item = IpSlice(
            org_id=DEMO_ORG_ID,
            site_id=DEMO_SITE_ID,
            created_by='seed',
            project_id=project.id,
            seq=slice_data['seq'],
            title=slice_data['title'],
            start_ms=slice_data['start_ms'],
            end_ms=slice_data['end_ms'],
        )
        session.add(slice_item)
        session.flush()
        for line_index, (offset_start, offset_end, text) in enumerate(slice_data['lines'], start=1):
            session.add(
                IpSliceLine(
                    org_id=DEMO_ORG_ID,
                    site_id=DEMO_SITE_ID,
                    created_by='seed',
                    slice_id=slice_item.id,
                    seq=line_index,
                    start_ms=slice_data['start_ms'] + offset_start,
                    end_ms=slice_data['start_ms'] + offset_end,
                    text=text,
                )
            )

    session.commit()
    session.refresh(project)
    return project
