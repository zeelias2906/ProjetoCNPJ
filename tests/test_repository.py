import sqlite3
from contextlib import closing

import pytest

from app.domain import CompanyData
from app.repository import CompanyRepository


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
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT count(*) FROM companies").fetchone()[0] == 1


@pytest.mark.parametrize("company", [CompanyData("04252011000110", " ", "Ativa")])
def test_invalid_update_preserves_existing_record(tmp_path, company):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    saved = repository.save(CompanyData("04252011000110", "Original", "Ativa"))
    with pytest.raises(ValueError):
        repository.save(company)
    assert repository.get(saved.cnpj) == saved
