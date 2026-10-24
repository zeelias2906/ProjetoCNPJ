"""Normalizacao dos dados cadastrais antes da persistencia."""

import re
import unicodedata

from app.scraping.finder import CompanyData
from app.validation import validate_cnpj


def normalize_cnpj(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("CNPJ deve ser texto.")
    value = value.strip()
    if re.fullmatch(r"[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2}", value):
        value = value.translate(str.maketrans("", "", "./-"))
    return validate_cnpj(value)


def normalize_text(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Campo cadastral deve ser texto.")
    value = " ".join(unicodedata.normalize("NFC", value).split()).upper()
    if not value:
        raise ValueError("Campo cadastral nao pode ser vazio.")
    return value


def normalize_company(company: CompanyData) -> CompanyData:
    status = normalize_text(company.situacao_cadastral)
    if status not in {"ATIVA", "BAIXADA", "SUSPENSA", "INAPTA", "NULA"}:
        raise ValueError("Situacao cadastral desconhecida.")
    return CompanyData(
        cnpj=normalize_cnpj(company.cnpj),
        razao_social=normalize_text(company.razao_social),
        situacao_cadastral=status,
    )
