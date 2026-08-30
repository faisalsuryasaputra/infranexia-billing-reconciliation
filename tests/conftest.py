"""
tests/conftest.py
Pytest test fixtures for Infranexia enterprise test suite.
Seeds a minimal SQLite database when running in CI (no Supabase).
"""

import os
import pytest
from app import app as flask_app
from infrastructure.database import db as _db


def _seed_ci_database():
    """Create minimal test data when running against empty SQLite (CI environment)."""
    from infrastructure.models import User, MasterOlo, BaTemplate

    # Only seed if database is empty (CI fresh SQLite)
    if User.query.first() is not None:
        return

    # 1. Create admin user
    admin = User(username='admin')
    admin.set_password('admin123')
    _db.session.add(admin)

    # 2. Create sample Master OLOs
    sample_olos = [
        {'name': 'AULIANET', 'area': 'KALIMANTAN', 'kontrak': 'PKS-001', 'account': '1001'},
        {'name': 'HYPERNET', 'area': 'KALIMANTAN', 'kontrak': 'PKS-002', 'account': '1002'},
        {'name': 'ICONNET', 'area': 'KALIMANTAN', 'kontrak': 'PKS-003', 'account': '1003'},
    ]
    for olo_data in sample_olos:
        olo = MasterOlo(**olo_data)
        _db.session.add(olo)

    _db.session.commit()


@pytest.fixture(scope='session')
def app():
    flask_app.config.update({
        'TESTING': True,
        'WTF_CSRF_ENABLED': False,
    })
    with flask_app.app_context():
        _db.create_all()
        _seed_ci_database()
        yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(app, client):
    """
    Authenticated test client logged in as 'admin'.
    """
    client.post('/login', data={'username': 'admin', 'password': 'admin123'})
    return client
