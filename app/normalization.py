import re
import unicodedata

from app.domain import CompanyData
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
    value = "".join(
        character
        for character in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(character)
    )
    value = " ".join(re.sub(r"[^A-Z0-9\s]", " ", value.upper()).split())
    if not value:
        raise ValueError("Campo cadastral não pode ser vazio.")
    return value


def normalize_company(company: CompanyData) -> CompanyData:
    status = normalize_text(company.situacao_cadastral)
    if status not in {"ATIVA", "BAIXADA", "SUSPENSA", "INAPTA", "NULA"}:
        raise ValueError("Situação cadastral desconhecida.")
    return CompanyData(
        cnpj=normalize_cnpj(company.cnpj),
        razao_social=normalize_text(company.razao_social),
        situacao_cadastral=status,
    )
