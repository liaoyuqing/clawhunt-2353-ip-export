"""导出上下文：把一次导出需要的只读数据聚合成不可变对象。"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.models import IpChapter, IpOutput, IpProject, IpSlice


def is_exportable(output: IpOutput) -> bool:
    """只有 review_status=approved 且 guest_confirmed=true 的产出才允许导出。"""
    return output.review_status == "approved" and bool(output.guest_confirmed)


@dataclass(frozen=True)
class ExportContext:
    """一次导出的全部输入。outputs 含未过门禁的产出，渲染时只取通过的。"""

    project: IpProject
    outputs: list[IpOutput]
    chapters: list[IpChapter]
    slices: list[IpSlice]
    exported_at: datetime
    export_format: str
    timezone_name: str

    @property
    def short_id(self) -> str:
        return self.project.id.hex[:8]

    @property
    def key_points(self) -> list[IpOutput]:
        items = [o for o in self.outputs if o.kind == "key_point" and is_exportable(o)]
        return sorted(items, key=lambda o: o.seq)

    @property
    def quotes(self) -> list[IpOutput]:
        items = [o for o in self.outputs if o.kind == "quote" and is_exportable(o)]
        return sorted(items, key=lambda o: o.seq)

    @property
    def exported_at_display(self) -> str:
        return self.exported_at.strftime("%Y-%m-%d %H:%M")
