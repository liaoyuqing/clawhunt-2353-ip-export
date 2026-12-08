"""Markdown 发布稿渲染。"""
from __future__ import annotations

from app.services.context import ExportContext
from app.services.timecode import format_clock


def render_markdown(context: ExportContext) -> str:
    """生成 Markdown 发布稿：标题、简介、嘉宾介绍、本期要点、章节时间轴、入选金句。"""
    project = context.project
    lines: list[str] = [f'# {project.title}', '']
    lines.append(
        f'> 项目短号：{context.short_id}　|　导出于 {context.exported_at_display} '
        f'（{context.timezone_name}）　|　格式：Markdown'
    )
    lines.append('')

    lines.append('## 简介')
    lines.append('')
    lines.extend(_paragraphs(project.summary))
    lines.append('')

    lines.append('## 嘉宾介绍')
    lines.append('')
    lines.extend(_paragraphs(project.guest_intro))
    lines.append('')

    lines.append('## 本期要点')
    lines.append('')
    if context.key_points:
        for index, point in enumerate(context.key_points, start=1):
            lines.append(f'{index}. {point.text.strip()}')
    else:
        lines.append('_本期暂无通过审核的要点。_')
    lines.append('')

    lines.append('## 章节时间轴')
    lines.append('')
    lines.append('| 序号 | 时间 | 章节 |')
    lines.append('| --- | --- | --- |')
    for chapter in context.chapters:
        title = chapter.title.strip().replace('|', '\\|')
        lines.append(f'| {chapter.seq} | {format_clock(chapter.start_ms)} | {title} |')
    lines.append('')

    lines.append('## 入选金句')
    lines.append('')
    if context.quotes:
        for quote in context.quotes:
            lines.append(f'> {quote.text.strip()}')
            lines.append('>')
            attribution = f'—— {quote.speaker or "嘉宾"}'
            if quote.at_ms is not None:
                attribution += f' · {format_clock(quote.at_ms)}'
            lines.append(f'> {attribution}')
            lines.append('')
    else:
        lines.append('_本期暂无通过审核的金句。_')
        lines.append('')

    lines.append('---')
    lines.append('')
    lines.append('_本文件由 IP 发布稿导出服务生成，数据均来自虚构测试项目。_')
    return '\n'.join(lines).rstrip() + '\n'


def _paragraphs(text: str) -> list[str]:
    """把多段描述转成 Markdown 段落（空行分隔）。"""
    blocks = [block.strip() for block in (text or '').split('\n\n') if block.strip()]
    return blocks or ['_暂无内容。_']
