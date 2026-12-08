"""用虚构演示项目调用导出接口，把三种格式的样例写入 samples/。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.db import build_engine, build_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed import seed_demo  # noqa: E402

SAMPLES_DIR = ROOT / 'samples'


def main() -> int:
    settings = Settings.from_env()
    engine = build_engine(settings.database_url)
    session = build_session_factory(engine)()
    try:
        project = seed_demo(session)
    finally:
        session.close()

    SAMPLES_DIR.mkdir(exist_ok=True)
    for old in SAMPLES_DIR.glob('ip-*'):
        old.unlink()

    app = create_app(settings)
    with TestClient(app) as client:
        for export_format in ('md', 'docx', 'srt'):
            response = client.get(
                f'/api/ip/projects/{project.id}/export',
                params={'format': export_format},
                headers={'X-Operator': 'demo-seed'},
            )
            if response.status_code != 200:
                print(f'{export_format}: HTTP {response.status_code} {response.text[:400]}')
                return 1
            filename = response.headers['x-export-filename']
            target = SAMPLES_DIR / filename
            target.write_bytes(response.content)
            print(
                f'{export_format}: {filename} | {len(response.content)} bytes | '
                f'audit={response.headers["x-export-audit-id"]}'
            )
    app.state.engine.dispose()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
