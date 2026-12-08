"""生成 docx 样式模板 app/templates/ip_export.docx（A4、固定页边距与段落样式）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from docx import Document  # noqa: E402
from docx.shared import Cm  # noqa: E402

from app.services.docx_export import STYLE_SPECS, ensure_styles  # noqa: E402

TEMPLATE_PATH = ROOT / 'app' / 'templates' / 'ip_export.docx'


def build() -> Path:
    """创建模板：A4 页面、固定页边距、固定段落样式。"""
    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.8)
    ensure_styles(document)
    document.add_paragraph('IP 发布稿样式模板：正文在导出时会被清空，只保留样式与页面设置。', style='IP Meta')
    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(TEMPLATE_PATH))
    return TEMPLATE_PATH


if __name__ == '__main__':
    path = build()
    print(f'模板已生成: {path}')
    print('样式: ' + ', '.join(STYLE_SPECS))
