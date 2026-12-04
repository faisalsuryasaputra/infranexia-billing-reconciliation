"""
tests/test_api.py
Integration test endpoint REST API.
"""


def test_health_check_public_is_minimal(client):
    res = client.get('/api/health')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'healthy'
    assert data['database']['status'] == 'connected'
    # Detail internal tidak dibocorkan ke pengguna anonim
    assert 'records' not in data['database']
    assert 'cache' not in data


def test_health_check_authenticated_has_details(auth_client):
    data = auth_client.get('/api/health').get_json()
    assert data['database']['type'] == 'SQLite'
    assert data['database']['records']['olos'] >= 1
    assert 'entries_count' in data['cache']


def test_openapi_spec_endpoint(client):
    res = client.get('/api/openapi.json')
    assert res.status_code == 200
    data = res.get_json()
    assert data['openapi'] == '3.0.3'
    assert '/api/health' in data['paths']
    assert '/api/olos' in data['paths']


def test_swagger_ui_endpoint(client):
    res = client.get('/api/docs')
    assert res.status_code == 200
    assert b'SwaggerUIBundle' in res.data


def test_unauthenticated_api_access_is_blocked(client):
    res = client.get('/api/olos')
    assert res.status_code == 401
    assert b'Unauthorized' in res.data


def test_unauthenticated_page_redirects_to_login(client):
    res = client.get('/')
    assert res.status_code == 302
    assert '/login' in res.headers['Location']


def test_login_rejects_wrong_password(client):
    res = client.post('/login', data={'username': 'admin', 'password': 'salah'})
    assert res.status_code == 302
    assert client.get('/api/olos').status_code == 401


def test_login_next_param_blocks_open_redirect(client):
    res = client.post('/login?next=https://evil.example/x', data={'username': 'admin', 'password': 'admin123'})
    assert res.status_code == 302
    assert res.headers['Location'] == '/'


def test_authenticated_olos_endpoint(auth_client):
    data = auth_client.get('/api/olos').get_json()
    assert data['success'] is True
    assert len(data['olos']) >= 1


def test_save_olo_sanitizes_html(auth_client):
    res = auth_client.post('/api/olos', json={'name': '<b>TESTNET</b>', 'area': 'KTI'})
    assert res.status_code == 200
    names = [o['name'] for o in auth_client.get('/api/olos').get_json()['olos']]
    assert 'TESTNET' in names
    assert not any('<' in n for n in names)
    assert auth_client.delete('/api/olos/TESTNET').status_code == 200


def test_authenticated_templates_endpoint(auth_client):
    data = auth_client.get('/api/templates').get_json()
    assert data['success'] is True
    assert data['templates'][0]['is_master'] is True


def test_template_delete_cannot_touch_non_template_files(auth_client, app):
    import os
    index_path = os.path.join(app.root_path, 'templates', 'index.html')
    assert os.path.exists(index_path)
    res = auth_client.delete('/api/templates/index.html')
    assert res.status_code == 404
    assert os.path.exists(index_path)


def test_template_download_cannot_read_non_template_files(auth_client):
    res = auth_client.get('/api/templates/download/login.html')
    assert res.status_code == 404


def test_authenticated_history_endpoint(auth_client):
    data = auth_client.get('/api/history').get_json()
    assert isinstance(data, list)


def test_adjustment_template_download(auth_client):
    res = auth_client.get('/api/adjustment/template')
    assert res.status_code == 200
    assert res.content_type == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    assert len(res.data) > 1000


def test_adjustment_tarifs_endpoint(auth_client):
    data = auth_client.get('/api/adjustment/tarifs').get_json()
    assert data['success'] is True
    assert len(data['packages']) >= 5


def test_csrf_required_for_api_writes(app, auth_client):
    """CSRF tidak lagi di-exempt: POST tanpa token ditolak, dengan token (dari halaman) diterima."""
    import re
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        res = auth_client.post('/api/pihak1', json={'nama': 'X', 'jabatan': 'Y'})
        assert res.status_code == 400

        page = auth_client.get('/').get_data(as_text=True)
        token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
        res = auth_client.post('/api/pihak1', json={'nama': 'Nama Uji', 'jabatan': 'Jabatan Uji'},
                               headers={'X-CSRFToken': token})
        assert res.status_code == 200
    finally:
        app.config['WTF_CSRF_ENABLED'] = False
