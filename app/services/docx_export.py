"""Word 发布稿渲染：基于固定段落样式模板生成 docx。"""
from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from app.services.context import ExportContext
from app.services.timecode import format_clock

DOCX_MEDIA_TYPE = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'


@dataclass(frozen=True)
class StyleSpec:
    """固定样式规格：字号、字重、颜色、行距、缩进全部写死。"""

    size_pt: float
    bold: bool = False
    italic: bool = False
    color_hex: str = '262626'
    font: str = 'Microsoft YaHei'
    east_asia_font: str = '微软雅黑'
    space_before_pt: float = 0
    space_after_pt: float = 6
    line_spacing: float = 1.5
    left_indent_cm: float | None = None


STYLE_SPECS: dict[str, StyleSpec] = {
    'IP Title': StyleSpec(size_pt=22, bold=True, color_hex='1F3864', line_spacing=1.15),
    'IP Meta': StyleSpec(size_pt=9, color_hex='7F7F7F', space_after_pt=14, line_spacing=1.0),
    'IP Heading 1': StyleSpec(size_pt=14, bold=True, color_hex='1F3864', space_before_pt=14, line_spacing=1.15),
    'IP Body': StyleSpec(size_pt=11),
    'IP Bullet': StyleSpec(size_pt=11, left_indent_cm=0.74),
    'IP Quote': StyleSpec(size_pt=11, italic=True, color_hex='595959', left_indent_cm=0.74),
    'IP Table Header': StyleSpec(size_pt=10, bold=True, color_hex='FFFFFF', line_spacing=1.0),
    'IP Table Cell': StyleSpec(size_pt=10, space_after_pt=0, line_spacing=1.15),
}

TABLE_WIDTHS = (Cm(1.6), Cm(2.6), Cm(12.4))


def ensure_styles(document: Document) -> None:
    """按固定规格创建/覆盖样式，模板自带的同名样式也会被重置为固定值。"""
    for name, spec in STYLE_SPECS.items():
        try:
            style = document.styles[name]
        except KeyError:
            style = document.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.font.name = spec.font
        style.font.size = Pt(spec.size_pt)
        style.font.bold = spec.bold
        style.font.italic = spec.italic
        style.font.color.rgb = RGBColor.from_string(spec.color_hex)
        _set_east_asia_font(style, spec)
        paragraph_format = style.paragraph_format
        paragraph_format.space_before = Pt(spec.space_before_pt)
        paragraph_format.space_after = Pt(spec.space_after_pt)
        paragraph_format.line_spacing = spec.line_spacing
        if spec.left_indent_cm is not None:
            paragraph_format.left_indent = Cm(spec.left_indent_cm)


def _set_east_asia_font(style, spec: StyleSpec) -> None:
    """中文字体必须写 w:eastAsia，否则 Word 会回落到默认宋体。"""
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:ascii'), spec.font)
    rfonts.set(qn('w:hAnsi'), spec.font)
    rfonts.set(qn('w:eastAsia'), spec.east_asia_font)


def render_docx(context: ExportContext, template_path: str | Path) -> bytes:
    """生成 docx 字节流；模板缺失时退化为默认文档并重建同名样式。"""
    document = _load_template(template_path)
    ensure_styles(document)
    _clear_body(document)
    document.core_properties.title = context.project.title
    document.core_properties.subject = 'IP 发布稿导出（虚构样例数据）'
    document.core_properties.author = 'IP 发布稿导出服务'

    _add_paragraph(document, context.project.title, 'IP Title')
    _add_paragraph(
        document,
        f'项目短号 {context.short_id}　|　导出于 {context.exported_at_display}（{context.timezone_name}）　|　格式 DOCX',
        'IP Meta',
    )

    _add_heading(document, '简介')
    _add_body(document, context.project.summary)
    _add_heading(document, '嘉宾介绍')
    _add_body(document, context.project.guest_intro)
    _add_heading(document, '本期要点')
    if context.key_points:
        for point in context.key_points:
            _add_paragraph(document, f'· {point.text.strip()}', 'IP Bullet')
    else:
        _add_paragraph(document, '本期暂无通过审核的要点。', 'IP Meta')

    _add_heading(document, '章节时间轴')
    _add_chapter_table(document, context)

    _add_heading(document, '入选金句')
    if context.quotes:
        for quote in context.quotes:
            _add_paragraph(document, f'“{quote.text.strip()}”', 'IP Quote')
            attribution = f'—— {quote.speaker or "嘉宾"}'
            if quote.at_ms is not None:
                attribution += f' · {format_clock(quote.at_ms)}'
            _add_paragraph(document, attribution, 'IP Meta')
    else:
        _add_paragraph(document, '本期暂无通过审核的金句。', 'IP Meta')

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _load_template(template_path: str | Path) -> Document:
    path = Path(template_path)
    if path.is_file():
        return Document(str(path))
    return Document()


def _clear_body(document: Document) -> None:
    """清空模板正文，只保留节属性（页面尺寸、页边距、页眉页脚）。"""
    body = document.element.body
    for child in list(body):
        if child.tag == qn('w:sectPr'):
            continue
        body.remove(child)


def _add_paragraph(document: Document, text: str, style: str):
    paragraph = document.add_paragraph(style=style)
    paragraph.add_run(text)
    return paragraph


def _add_heading(document: Document, text: str) -> None:
    _add_paragraph(document, text, 'IP Heading 1')


def _add_body(document: Document, text: str) -> None:
    """正文按空行拆段；段内换行用软回车保留。"""
    blocks = [block.strip() for block in (text or '').split('\n\n') if block.strip()]
    if not blocks:
        _add_paragraph(document, '暂无内容。', 'IP Meta')
        return
    for block in blocks:
        paragraph = document.add_paragraph(style='IP Body')
        for index, line in enumerate(block.split('\n')):
            if index:
                paragraph.add_run().add_break()
            paragraph.add_run(line)


def _add_chapter_table(document: Document, context: ExportContext) -> None:
    table = document.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    table.autofit = False
    for index, title in enumerate(('序号', '时间', '章节')):
        cell = table.rows[0].cells[index]
        cell.width = TABLE_WIDTHS[index]
        _shade_cell(cell, '1F3864')
        paragraph = cell.paragraphs[0]
        paragraph.style = 'IP Table Header'
        paragraph.add_run(title)
    for chapter in context.chapters:
        row = table.add_row()
        values = (str(chapter.seq), format_clock(chapter.start_ms), chapter.title)
        for index, value in enumerate(values):
            cell = row.cells[index]
            cell.width = TABLE_WIDTHS[index]
            paragraph = cell.paragraphs[0]
            paragraph.style = 'IP Table Cell'
            paragraph.add_run(value)
        if chapter.summary:
            extra = row.cells[2].add_paragraph(style='IP Table Cell')
            extra.add_run(chapter.summary)


def _shade_cell(cell, color_hex: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement('w:shd')
    shading.set(qn('w:val'), 'clear')
    shading.set(qn('w:color'), 'auto')
    shading.set(qn('w:fill'), color_hex)
    properties.append(shading)
