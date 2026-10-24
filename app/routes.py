"""Rota integrada de consulta de CNPJ."""

from typing import Annotated

from fastapi import APIRouter, Path, Request

from app.models import CNPJ, CNPJResponse, ErrorResponse

router = APIRouter(prefix="/cnpj", tags=["CNPJ"])


@router.get(
    "/{cnpj}",
    response_model=CNPJResponse,
    summary="Consultar dados cadastrais de CNPJ",
    responses={status: {"model": ErrorResponse} for status in (422, 500, 502, 503, 504)},
)
async def consult_cnpj(
    request: Request, cnpj: Annotated[CNPJ, Path(description="CNPJ com 14 digitos numericos")]
) -> CNPJResponse:
    company = await request.app.state.consultation_service.consult(cnpj)
    return CNPJResponse(
        cnpj=company.cnpj,
        razao_social=company.razao_social,
        situacao_cadastral=company.situacao_cadastral,
    )
