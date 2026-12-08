"""AC1：docx 可被 Word 打开（OPC 结构 + python-docx 读回），样式固定。"""
from __future__ import annotations

import zipfile
from io import BytesIO

from docx import Document
from docx.shared import Pt

from tests.support import create_project


def _export_docx(client, session_factory) -> tuple[bytes, str]:
    session = session_factory()
    project = create_project(session)
    project_id = project.id
    session.close()
    response = client.get(
        f'/api/ip/projects/{project_id}/export',
        params={'format': 'docx'},
        headers={'X-Operator': 'qa-docx'},
    )
    assert response.status_code == 200, response.text
    return response.content, response.headers['x-export-filename']


def test_docx_is_valid_opc_package(client, session_factory):
    content, filename = _export_docx(client, session_factory)
    assert filename.endswith('.docx')
    assert content[:2] == b'PK'
    with zipfile.ZipFile(BytesIO(content)) as archive:
        names = set(archive.namelist())
        assert archive.testzip() is None
    for part in ('[Content_Types].xml', 'word/document.xml', 'word/styles.xml', 'docProps/core.xml'):
        assert part in names, part


def test_docx_reads_back_with_fixed_styles(client, session_factory):
    content, _ = _export_docx(client, session_factory)
    document = Document(BytesIO(content))

    assert document.paragraphs[0].text == '测试项目：会员空间主理人访谈'
    assert document.paragraphs[0].style.name == 'IP Title'
    assert document.styles['IP Title'].font.size == Pt(22)
    assert document.styles['IP Title'].font.bold is True
    assert document.styles['IP Heading 1'].font.size == Pt(14)
    assert document.styles['IP Body'].font.size == Pt(11)
    assert document.styles['IP Body'].paragraph_format.line_spacing == 1.5

    texts = [paragraph.text for paragraph in document.paragraphs]
    for heading in ('简介', '嘉宾介绍', '本期要点', '章节时间轴', '入选金句'):
        assert heading in texts
    assert any('要点一：会员续费来自线索' in text for text in texts)
    assert any('会员空间卖的不是面积' in text for text in texts)

    assert len(document.tables) == 1
    table = document.tables[0]
    assert table.rows[0].cells[2].text == '章节'
    assert len(table.rows) == 3
    assert table.rows[1].cells[1].text == '00:00'


def test_docx_uses_configured_template(client, app):
    template_before = Document(app.state.settings.docx_template_path)
    # 模板本身已经带固定样式，且正文会被导出时清空
    for style_name in ('IP Title', 'IP Meta', 'IP Heading 1', 'IP Body', 'IP Bullet', 'IP Quote'):
        assert style_name in [style.name for style in template_before.styles]
