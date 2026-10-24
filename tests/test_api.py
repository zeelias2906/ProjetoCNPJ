import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_consult_valid_cnpj():
    response = client.get("/cnpj/04252011000110")
    assert response.status_code == 200
    assert response.json() == {"cnpj": "04252011000110", "valido": True}


@pytest.mark.parametrize("cnpj", ["123", "00000000000000", "11222333000180", "abcdefghijklmn", "11222333000181%20"])
def test_consult_invalid_cnpj(cnpj):
    response = client.get(f"/cnpj/{cnpj}")
    assert response.status_code == 422
    assert response.json()["detail"]


def test_openapi_exposes_route():
    assert "/cnpj/{cnpj}" in client.get("/openapi.json").json()["paths"]
