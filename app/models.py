"""Contratos de entrada e saida da API."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.validation import validate_cnpj

CNPJ = Annotated[str, Field(strict=True), AfterValidator(validate_cnpj)]


class CNPJQuery(BaseModel):
    cnpj: CNPJ


class CNPJResponse(BaseModel):
    cnpj: CNPJ
    valido: Literal[True] = True
    razao_social: str
    situacao_cadastral: Literal["ATIVA", "BAIXADA", "SUSPENSA", "INAPTA", "NULA"]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail
    request_id: str
