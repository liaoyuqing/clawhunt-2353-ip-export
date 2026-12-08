"""测试夹具：真实 PostgreSQL + Alembic 迁移；每个用例前清空业务表。"""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.config import Settings
from app.db import build_session_factory
from app.main import create_app

ROOT = Path(__file__).resolve().parents[1]
TEST_TABLES = (
    'ip_export_audit',
    'ip_slice_line',
    'ip_slice',
    'ip_chapter',
    'ip_output',
    'ip_project',
)


def test_database_url() -> str:
    """测试库地址只从环境变量读取；仓库里不保存任何口令。"""
    url = (os.environ.get('TEST_DATABASE_URL') or '').strip()
    if not url:
        pytest.exit('未设置 TEST_DATABASE_URL：请指向一个可以清空的 PostgreSQL 测试库', returncode=2)
    return url


@pytest.fixture(scope='session')
def db_engine():
    engine = create_engine(test_database_url(), future=True)
    with engine.begin() as connection:
        connection.execute(text('DROP SCHEMA IF EXISTS public CASCADE'))
        connection.execute(text('CREATE SCHEMA public'))
    previous = os.environ.get('DATABASE_URL')
    os.environ['DATABASE_URL'] = test_database_url()
    try:
        config = Config(str(ROOT / 'alembic.ini'))
        config.set_main_option('script_location', str(ROOT / 'alembic'))
        command.upgrade(config, 'head')
    finally:
        if previous is None:
            os.environ.pop('DATABASE_URL', None)
        else:
            os.environ['DATABASE_URL'] = previous
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(db_engine):
    with db_engine.begin() as connection:
        connection.execute(text(f'TRUNCATE TABLE {", ".join(TEST_TABLES)} RESTART IDENTITY CASCADE'))
    yield


@pytest.fixture()
def session_factory(db_engine):
    return build_session_factory(db_engine)


@pytest.fixture()
def settings():
    return Settings(
        database_url=test_database_url(),
        redis_url=(os.environ.get('TEST_REDIS_URL') or '').strip() or None,
        docx_template_path=str(ROOT / 'app' / 'templates' / 'ip_export.docx'),
        export_timezone='Asia/Shanghai',
        redis_timeout_seconds=0.5,
    )


@pytest.fixture()
def app(settings):
    application = create_app(settings)
    yield application
    application.state.engine.dispose()


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client
