"""
tests/test_api.py
Integration tests for REST API endpoints: health check, Swagger UI, OLO list, and template retrieval.
Assertions are CI-adaptive: works with both Supabase (150+ OLOs) and seeded SQLite (3 OLOs).
"""


def test_health_check_endpoint(client):
    res = client.get('/api/health')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'healthy'
    assert 'database' in data
    assert data['database']['status'] == 'connected'
    assert data['database']['records']['olos'] >= 1  # At least seeded OLOs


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
    assert b'Infranexia API Documentation' in res.data


def test_unauthenticated_api_access_is_blocked(client):
    # Unauthenticated access to protected API should return 401
    res = client.get('/api/olos')
    assert res.status_code == 401
    assert b'Unauthorized' in res.data


def test_authenticated_olos_endpoint(auth_client):
    res = auth_client.get('/api/olos')
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert len(data['olos']) >= 1  # At least seeded OLOs


def test_authenticated_templates_endpoint(auth_client):
    res = auth_client.get('/api/templates')
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    # Universal Master Template (filesystem) should always be detected
    assert isinstance(data['templates'], list)


def test_authenticated_history_endpoint(auth_client):
    res = auth_client.get('/api/history')
    assert res.status_code == 200
    data = res.get_json()
    assert isinstance(data, list)


def test_adjustment_template_download(auth_client):
    res = auth_client.get('/api/adjustment/template')
    assert res.status_code == 200
    assert res.content_type == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    assert len(res.data) > 1000  # Valid Excel binary


def test_adjustment_tarifs_endpoint(auth_client):
    res = auth_client.get('/api/adjustment/tarifs')
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert len(data['packages']) >= 5
