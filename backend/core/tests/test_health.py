"""
Test del endpoint de salud (/api/v1/health/).
"""

import pytest


@pytest.mark.django_db
def test_health_check_sin_autenticar_responde_200(api_client):
    resp = api_client.get("/api/v1/health/")
    assert resp.status_code == 200
    assert resp.data["data"]["status"] == "ok"
