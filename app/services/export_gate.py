"""导出门禁：只导出 review_status=approved 且 guest_confirmed=true 的产出。"""
from __future__ import annotations

from app.models import IpOutput


def unmet_requirements(outputs: list[IpOutput]) -> list[dict[str, object]]:
    """列出所有不满足导出门禁的产出；返回空列表表示可以导出。"""
    unmet: list[dict[str, object]] = []
    for output in outputs:
        reasons: list[str] = []
        if output.review_status != "approved":
            reasons.append(f"review_status={output.review_status}")
        if not output.guest_confirmed:
            reasons.append("guest_confirmed=false")
        if not reasons:
            continue
        unmet.append(
            {
                "output_id": str(output.id),
                "kind": output.kind,
                "seq": output.seq,
                "review_status": output.review_status,
                "guest_confirmed": bool(output.guest_confirmed),
                "reasons": reasons,
            }
        )
    return unmet
