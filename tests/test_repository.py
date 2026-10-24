import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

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
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT count(*) FROM companies").fetchone()[0] == 1


def test_missing_company(tmp_path):
    assert CompanyRepository(tmp_path / "db.sqlite3").get("04252011000110") is None


@pytest.mark.parametrize(
    "company",
    [
        CompanyData("04252011000111", "Empresa", "Ativa"),
        CompanyData("04252011000110", " ", "Ativa"),
        CompanyData("04252011000110", "Empresa", "Desconhecida"),
    ],
)
def test_invalid_update_preserves_existing_record(tmp_path, company):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    saved = repository.save(CompanyData("04252011000110", "Original", "Ativa"))
    with pytest.raises(ValueError):
        repository.save(company)
    assert repository.get(saved.cnpj) == saved


def test_sql_characters_are_stored_as_data(tmp_path):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    saved = repository.save(
        CompanyData("04252011000110", "Empresa'); DROP TABLE companies; --", "Ativa")
    )
    assert repository.get(saved.cnpj) == saved


def test_database_rejects_duplicate_primary_key(tmp_path):
    path = tmp_path / "db.sqlite3"
    repository = CompanyRepository(path)
    saved = repository.save(CompanyData("04252011000110", "Empresa", "Ativa"))
    with (
        closing(sqlite3.connect(path)) as connection,
        connection,
        pytest.raises(sqlite3.IntegrityError),
    ):
        connection.execute("INSERT INTO companies VALUES (?, ?, ?)", (saved.cnpj, "OUTRA", "ATIVA"))


def test_records_remain_independent(tmp_path):
    repository = CompanyRepository(tmp_path / "db.sqlite3")
    first = repository.save(CompanyData("04252011000110", "Primeira", "Ativa"))
    second = repository.save(CompanyData("11222333000181", "Segunda", "Baixada"))
    assert repository.get(first.cnpj) == first
    assert repository.get(second.cnpj) == second


def test_memory_database_is_rejected():
    with pytest.raises(ValueError):
        CompanyRepository(":memory:")


def test_database_lock_does_not_partially_update(tmp_path, monkeypatch):
    path = tmp_path / "locked.sqlite3"
    repository = CompanyRepository(path)
    saved = repository.save(CompanyData("04252011000110", "Original", "Ativa"))
    connect = sqlite3.connect

    def immediate_connection():
        connection = connect(path, timeout=0)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(repository, "_connect", immediate_connection)
    with closing(connect(path)) as lock:
        lock.execute("BEGIN IMMEDIATE")
        try:
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                repository.save(CompanyData(saved.cnpj, "Atualizada", "Baixada"))
        finally:
            lock.rollback()
    assert repository.get(saved.cnpj) == saved
    assert (
        repository.save(CompanyData(saved.cnpj, "Atualizada", "Baixada")).situacao_cadastral
        == "BAIXADA"
    )


def test_concurrent_upserts_preserve_single_record(tmp_path):
    path = tmp_path / "concurrent.sqlite3"
    repository = CompanyRepository(path)
    companies = [CompanyData("04252011000110", f"Empresa {i}", "Ativa") for i in range(12)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(repository.save, companies))
    saved = repository.get("04252011000110")
    assert saved in results
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT count(*) FROM companies").fetchone()[0] == 1
