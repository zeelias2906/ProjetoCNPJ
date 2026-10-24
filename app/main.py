import asyncio
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.config import Settings
from app.logging_config import configure_logging, logger
from app.repository import CompanyRepository
from app.routes import router
from app.service import ConsultationError, ConsultationService


def error_response(request: Request, status: int, code: str, message: str):
    log = logger.error if status == 500 else logger.warning
    log(
        "consultation_failed",
        extra={"request_id": request.state.request_id, "status_code": status, "error_code": code},
    )
    return JSONResponse(
        status_code=status,
        content={
            "detail": {"code": code, "message": message},
            "request_id": request.state.request_id,
        },
    )


def create_app(settings: Settings | None = None, *, scraper=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application):
        config = settings or Settings.from_env()
        configure_logging(config.log_level)
        repository = await asyncio.to_thread(CompanyRepository, config.database_path)
        kwargs = {"scraper": scraper} if scraper is not None else {}
        application.state.consultation_service = ConsultationService(repository, config, **kwargs)
        yield

    application = FastAPI(
        title="Extrator de Dados de Compliance (CNPJ)", version="0.1.0", lifespan=lifespan
    )
    application.include_router(router)

    @application.middleware("http")
    async def request_logging(request, call_next):
        request.state.request_id = uuid4().hex
        start = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            response = error_response(
                request, 500, "internal_error", "Erro interno ao processar a consulta."
            )
        response.headers["X-Request-ID"] = request.state.request_id
        logger.info(
            "http_request",
            extra={
                "request_id": request.state.request_id,
                "status_code": response.status_code,
                "duration_ms": round((perf_counter() - start) * 1000, 2),
            },
        )
        return response

    @application.exception_handler(ConsultationError)
    async def consultation_error(request, exc):
        return error_response(request, exc.status_code, exc.code, str(exc))

    @application.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return error_response(
            request,
            422,
            "invalid_request",
            "Verifique os parametros. CNPJ deve conter 14 digitos validos, sem mascara.",
        )

    @application.exception_handler(HTTPException)
    async def http_error(request, exc):
        response = error_response(
            request, exc.status_code, "http_error", "Requisicao HTTP nao atendida."
        )
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    return application


app = create_app()
