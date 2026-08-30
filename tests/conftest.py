"""
tests/conftest.py
Pytest test fixtures for Infranexia enterprise test suite.
"""

import os
import pytest
from app import app as flask_app
from infrastructure.database import db

@pytest.fixture(scope='session')
def app():
    flask_app.config.update({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,  # Disable CSRF in API unit tests
    })
    with flask_app.app_context():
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
