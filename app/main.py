"""FastAPI 应用工厂；配置只从环境变量读取。"""
from __future__ import annotations

from fastapi import FastAPI
from redis import Redis
from sqlalchemy import text

from app.api.export import router as export_router
from app.config import Settings
from app.db import build_engine, build_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    """创建应用。测试传入自定义 Settings，生产走 Settings.from_env()。"""
    settings = settings or Settings.from_env()
    engine = build_engine(settings.database_url)
    session_factory = build_session_factory(engine)

    redis_client: Redis | None = None
    if settings.redis_url:
        redis_client = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=settings.redis_timeout_seconds,
            socket_timeout=settings.redis_timeout_seconds,
        )

    app = FastAPI(
        title='会员空间平台 · IP 发布稿导出服务',
        version='1.0.0',
        description='个人 IP 内容助手：把已审核的 IP 项目导出为 Markdown、Word 与 SRT 字幕包。',
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.redis = redis_client

    app.include_router(export_router)

    @app.get('/healthz', tags=['ops'], summary='健康检查')
    def healthz() -> dict[str, str]:
        database_status = 'ok'
        try:
            with engine.connect() as connection:
                connection.execute(text('SELECT 1'))
        except Exception as exc:  # noqa: BLE001 - 健康检查只报告状态
            database_status = f'error: {exc.__class__.__name__}'
        redis_status = 'disabled'
        if redis_client is not None:
            try:
                redis_client.ping()
                redis_status = 'ok'
            except Exception as exc:  # noqa: BLE001 - 健康检查只报告状态
                redis_status = f'error: {exc.__class__.__name__}'
        return {
            'status': 'ok' if database_status == 'ok' else 'degraded',
            'database': database_status,
            'redis': redis_status,
        }

    return app
