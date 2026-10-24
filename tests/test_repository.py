import sqlite3

import pytest

from app.repository import CompanyRepository
from app.scraping.finder import CompanyData


def test_creates_database_and_persists_normalized_company(tmp_path):
    path = tmp_path / "nested" / "companies.sqlite3"
    repository = CompanyRepository(path)
    saved = repository.save(CompanyData("04.252.011/0001-10", "  empresa\n ltda ", " ativa "))
    assert saved == CompanyData("04252011000110", "EMPRESA LTDA", "ATIVA")
    assert CompanyRepository(path).get("04.252.011/0001-10") == saved


def test_upsert_does_not_duplicate_rows(tmp_path):
    path = tmp_path / "companies.sqlite3"
    repository = CompanyRepository(path)
    original = CompanyData("04252011000110", "Empresa", "Ativa")
    repository.save(original)
    repository.save(original)
    updated = repository.save(CompanyData(original.cnpj, "Novo Nome", "Baixada"))
    assert repository.get(original.cnpj) == updated
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT count(*) FROM companies").fetchone()[0] == 1


def test_missing_company(tmp_path):
    assert CompanyRepository(tmp_path / "db.sqlite3").get("04252011000110") is None


@pytest.mark.parametrize("company", [
    CompanyData("04252011000111", "Empresa", "Ativa"),
    CompanyData("04252011000110", " ", "Ativa"),
    CompanyData("04252011000110", "Empresa", "Desconhecida"),
])
def test_invalid_update_preserves_existing_record(tmp_path, company):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    saved = repository.save(CompanyData("04252011000110", "Original", "Ativa"))
    with pytest.raises(ValueError):
        repository.save(company)
    assert repository.get(saved.cnpj) == saved


def test_sql_characters_are_stored_as_data(tmp_path):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    saved = repository.save(CompanyData("04252011000110", "Empresa'); DROP TABLE companies; --", "Ativa"))
    assert repository.get(saved.cnpj) == saved


def test_database_rejects_duplicate_primary_key(tmp_path):
    path = tmp_path / "db.sqlite3"
    repository = CompanyRepository(path)
    saved = repository.save(CompanyData("04252011000110", "Empresa", "Ativa"))
    with sqlite3.connect(path) as connection, pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO companies VALUES (?, ?, ?)", (saved.cnpj, "OUTRA", "ATIVA"))


def test_records_remain_independent(tmp_path):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    first = repository.save(CompanyData("04252011000110", "Primeira", "Ativa"))
    second = repository.save(CompanyData("11222333000181", "Segunda", "Baixada"))
    assert repository.get(first.cnpj) == first
    assert repository.get(second.cnpj) == second
