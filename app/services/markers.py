"""脱敏标记检测：导出内容里不得残留 [PHONE_1] 之类的标记。"""
from __future__ import annotations

import re
from collections.abc import Iterator

from app.services.context import ExportContext

MARKER_PATTERN = re.compile(r"\[[A-Z][A-Z0-9_]*_\d+\]")


def iter_text_fields(context: ExportContext) -> Iterator[tuple[str, str]]:
    """遍历所有会写进导出文件的文本字段，附带可供定位的字段路径。"""
    yield "project.title", context.project.title or ""
    yield "project.summary", context.project.summary or ""
    yield "project.guest_intro", context.project.guest_intro or ""
    for index, output in enumerate(context.outputs):
        yield f"outputs[{index}].text", output.text or ""
        if output.speaker:
            yield f"outputs[{index}].speaker", output.speaker
    for index, chapter in enumerate(context.chapters):
        yield f"chapters[{index}].title", chapter.title or ""
        if chapter.summary:
            yield f"chapters[{index}].summary", chapter.summary
    for index, slice_item in enumerate(context.slices):
        yield f"slices[{index}].title", slice_item.title or ""
        for line_index, line in enumerate(slice_item.lines):
            yield f"slices[{index}].lines[{line_index}].text", line.text or ""


def find_markers(context: ExportContext) -> list[dict[str, str]]:
    """返回所有命中的脱敏标记（字段路径 + 标记原文，不回传整段内容）。"""
    matches: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for field, text in iter_text_fields(context):
        for found in MARKER_PATTERN.finditer(text):
            key = (field, found.group(0))
            if key in seen:
                continue
            seen.add(key)
            matches.append({"field": field, "marker": found.group(0)})
    return matches
