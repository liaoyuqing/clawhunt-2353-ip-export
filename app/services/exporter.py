"""导出编排：文件名 -> 按格式渲染 -> 统一返回载荷。"""
from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

from app.services.context import ExportContext
from app.services.docx_export import DOCX_MEDIA_TYPE, render_docx
from app.services.filenames import export_filename
from app.services.markdown_export import render_markdown
from app.services.srt_export import normalize_cues, render_srt

MEDIA_TYPES = {
    'md': 'text/markdown; charset=utf-8',
    'docx': DOCX_MEDIA_TYPE,
    'srt': 'application/zip',
}


@dataclass(frozen=True)
class ExportPayload:
    """一次导出的产物：文件名、媒体类型、字节内容。"""

    filename: str
    media_type: str
    content: bytes


def render_export(context: ExportContext, *, template_path: str | Path) -> ExportPayload:
    filename = export_filename(
        context.project.id, context.export_format, context.exported_at, context.timezone_name
    )
    if context.export_format == 'md':
        content = render_markdown(context).encode('utf-8')
    elif context.export_format == 'docx':
        content = render_docx(context, template_path)
    elif context.export_format == 'srt':
        content = _build_srt_archive(context)
    else:
        raise ValueError(f'不支持的导出格式: {context.export_format}')
    return ExportPayload(
        filename=filename,
        media_type=MEDIA_TYPES[context.export_format],
        content=content,
    )


def _build_srt_archive(context: ExportContext) -> bytes:
    """每条切片一个 srt 文件，另附 manifest.json，整体打包为 zip。"""
    manifest: dict[str, object] = {
        'format': 'srt',
        'project_short_id': context.short_id,
        'project_title': context.project.title,
        'exported_at': context.exported_at.isoformat(),
        'timecode_origin': '00:00:00,000',
        'timecode_reference': '每条切片相对切片起点计时',
        'slices': [],
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for slice_item in sorted(context.slices, key=lambda item: item.seq):
            cues = normalize_cues(slice_item)
            filename = f'slice-{slice_item.seq:02d}.srt'
            archive.writestr(filename, render_srt(cues).encode('utf-8'))
            manifest['slices'].append(
                {
                    'file': filename,
                    'slice_id': str(slice_item.id),
                    'seq': slice_item.seq,
                    'title': slice_item.title,
                    'start_ms': slice_item.start_ms,
                    'end_ms': slice_item.end_ms,
                    'duration_ms': max(0, slice_item.end_ms - slice_item.start_ms),
                    'cue_count': len(cues),
                }
            )
        archive.writestr(
            'manifest.json',
            json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8'),
        )
    return buffer.getvalue()
