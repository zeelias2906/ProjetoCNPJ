from dataclasses import dataclass


@dataclass(frozen=True)
class CompanyData:
    cnpj: str
    razao_social: str
    situacao_cadastral: str
