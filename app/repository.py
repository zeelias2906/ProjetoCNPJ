"""Persistencia SQLite com uma linha por CNPJ e atualizacao atomica."""

import sqlite3
from contextlib import closing
from pathlib import Path

from app.normalization import normalize_cnpj, normalize_company
from app.scraping.finder import CompanyData


class CompanyRepository:
    def __init__(self, database: str | Path = "data/companies.sqlite3") -> None:
        self.database = Path(database)
        if str(database) == ":memory:":
            raise ValueError("Use um arquivo SQLite para persistencia entre operacoes.")
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS companies (
                    cnpj TEXT PRIMARY KEY NOT NULL
                        CHECK (length(cnpj) = 14 AND cnpj NOT GLOB '*[^0-9]*'),
                    razao_social TEXT NOT NULL CHECK (length(trim(razao_social)) > 0),
                    situacao_cadastral TEXT NOT NULL CHECK (
                        situacao_cadastral IN ('ATIVA', 'BAIXADA', 'SUSPENSA', 'INAPTA', 'NULA')
                    )
                )
            """)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def save(self, company: CompanyData) -> CompanyData:
        company = normalize_company(company)
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO companies (cnpj, razao_social, situacao_cadastral)
                VALUES (?, ?, ?)
                ON CONFLICT(cnpj) DO UPDATE SET
                    razao_social = excluded.razao_social,
                    situacao_cadastral = excluded.situacao_cadastral
            """,
                (company.cnpj, company.razao_social, company.situacao_cadastral),
            )
        return company

    def get(self, cnpj: str) -> CompanyData | None:
        cnpj = normalize_cnpj(cnpj)
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT cnpj, razao_social, situacao_cadastral FROM companies WHERE cnpj = ?",
                (cnpj,),
            ).fetchone()
        return CompanyData(**dict(row)) if row is not None else None
