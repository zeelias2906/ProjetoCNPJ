"""Rotas da etapa inicial de validacao."""

from typing import Annotated

from fastapi import APIRouter, Path

from app.models import CNPJ, CNPJResponse

router = APIRouter(prefix="/cnpj", tags=["CNPJ"])


@router.get("/{cnpj}", response_model=CNPJResponse, summary="Validar CNPJ numerico")
def consult_cnpj(cnpj: Annotated[CNPJ, Path(description="CNPJ com 14 digitos numericos")]) -> CNPJResponse:
    return CNPJResponse(cnpj=cnpj)
