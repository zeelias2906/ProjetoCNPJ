import sqlite3
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.repository import CompanyRepository
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.scraping.finder import CompanyData


@pytest.fixture
def api(tmp_path):
    path = tmp_path / "api.sqlite3"
    scraper = AsyncMock(return_value=CompanyData("04252011000110", "  empresa\t ltda ", " ativa "))
    with TestClient(create_app(Settings(database_path=str(path)), scraper=scraper)) as client:
        yield client, scraper, path


def test_consult_valid_cnpj(api):
    client, scraper, path = api
    response = client.get("/cnpj/04252011000110")
    assert response.status_code == 200
    assert response.json() == {
        "cnpj": "04252011000110",
        "valido": True,
        "razao_social": "EMPRESA LTDA",
        "situacao_cadastral": "ATIVA",
    }
    assert response.headers["X-Request-ID"]
    assert CompanyRepository(path).get("04252011000110").razao_social == "EMPRESA LTDA"
    scraper.assert_awaited_once_with("04252011000110", timeout_ms=30_000)
    scraper.return_value = CompanyData("04252011000110", "Nome atualizado", "Baixada")
    assert client.get("/cnpj/04252011000110").json()["situacao_cadastral"] == "BAIXADA"
    assert CompanyRepository(path).get("04252011000110").razao_social == "NOME ATUALIZADO"


@pytest.mark.parametrize(
    "cnpj", ["123", "00000000000000", "11222333000180", "abcdefghijklmn", "11222333000181%20"]
)
def test_consult_invalid_cnpj(api, cnpj):
    client, scraper, _ = api
    response = client.get(f"/cnpj/{cnpj}")
    assert response.status_code == 422
    assert response.json()["detail"]
    assert response.json()["detail"]["code"] == "invalid_request"
    scraper.assert_not_awaited()


def test_openapi_exposes_route(api):
    client, _, _ = api
    assert "/cnpj/{cnpj}" in client.get("/openapi.json").json()["paths"]


@pytest.mark.parametrize(
    "error,status,code",
    [
        (PortalTimeoutError("private detail"), 504, "portal_timeout"),
        (PortalUnavailableError("private detail"), 503, "portal_unavailable"),
        (ExtractionError("private detail"), 502, "invalid_portal_data"),
        (RuntimeError("private detail"), 500, "internal_error"),
    ],
)
def test_portal_errors_are_sanitized_and_not_saved(api, error, status, code):
    client, scraper, path = api
    scraper.side_effect = error
    response = client.get("/cnpj/04252011000110")
    assert response.status_code == status
    assert response.json()["detail"]["code"] == code
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert "private detail" not in response.text
    assert CompanyRepository(path).get("04252011000110") is None


def test_invalid_portal_data_not_saved(api):
    client, scraper, path = api
    scraper.return_value = CompanyData("04252011000110", "Empresa", "Unknown")
    assert client.get("/cnpj/04252011000110").status_code == 502
    assert CompanyRepository(path).get("04252011000110") is None


def test_storage_failure(api, monkeypatch):
    client, _, _ = api

    def fail(*args):
        raise sqlite3.OperationalError("private database path")

    monkeypatch.setattr(CompanyRepository, "save", fail)
    response = client.get("/cnpj/04252011000110")
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "storage_unavailable"


def test_http_errors_follow_schema(api):
    client, _, _ = api
    assert client.get("/missing").status_code == 404
    response = client.post("/cnpj/04252011000110")
    assert response.status_code == 405
    assert response.json()["detail"]["code"] == "http_error"
    assert "GET" in response.headers["allow"]
