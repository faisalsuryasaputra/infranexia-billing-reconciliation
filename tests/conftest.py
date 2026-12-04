"""
tests/conftest.py
Fixture pytest. Environment di-set SEBELUM app diimpor sehingga test selalu memakai
database SQLite sementara — tidak pernah DATABASE_URL dari .env (mis. Supabase produksi).
"""
import os
import shutil
import tempfile

import pytest

_TMP = tempfile.mkdtemp(prefix="infranexia_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TMP, 'test.db')}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["SECURITY_LOG_DIR"] = _TMP
os.environ["HISTORY_DIR"] = os.path.join(_TMP, "history")
os.environ["SCMAPS_ENABLED"] = "0"
os.environ["AUTO_CREATE_TABLES"] = "1"

from app import app as flask_app  # noqa: E402
from infrastructure.cache import app_cache  # noqa: E402
from infrastructure.database import db as _db, limiter  # noqa: E402

ADMIN_USER = "admin"
ADMIN_PASSWORD = "admin123"


def _seed_test_database():
    from infrastructure.models import User, MasterOlo

    admin = User(username=ADMIN_USER)
    admin.set_password(ADMIN_PASSWORD)
    _db.session.add(admin)
    for olo in (
        {'name': 'AULIANET', 'area': 'KALIMANTAN', 'kontrak': 'PKS-001', 'account': '1001',
         'aliases': ['AULIANET', 'AULIA'], 'status': 'VERIFIED'},
        {'name': 'JEFFNET', 'area': 'KALIMANTAN', 'kontrak': 'PKS-002', 'account': '1002',
         'aliases': ['JEFFNET', 'JEFF'], 'status': 'VERIFIED'},
    ):
        _db.session.add(MasterOlo(**olo))
    _db.session.commit()


@pytest.fixture(scope='session')
def app():
    flask_app.config.update({'TESTING': True, 'WTF_CSRF_ENABLED': False})
    limiter.enabled = False
    # Jangan menahan app context selama sesi: `g` (user login, token CSRF) akan bocor antar request.
    with flask_app.app_context():
        _db.create_all()
        _seed_test_database()
    yield flask_app
    shutil.rmtree(_TMP, ignore_errors=True)


@pytest.fixture(autouse=True)
def _clean_state(app):
    """Setiap test mulai dengan cache kosong, folder riwayat kosong, dan tanpa data riwayat."""
    app_cache.clear()
    hdir = app.config['HISTORY_DIR']
    shutil.rmtree(hdir, ignore_errors=True)
    os.makedirs(hdir, exist_ok=True)
    yield
    with app.app_context():
        from infrastructure.models import ReportFile, HistoryReport
        ReportFile.query.delete()
        HistoryReport.query.delete()
        _db.session.commit()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(app):
    c = app.test_client()
    res = c.post('/login', data={'username': ADMIN_USER, 'password': ADMIN_PASSWORD})
    assert res.status_code == 302
    return c
