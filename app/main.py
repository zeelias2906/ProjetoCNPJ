from fastapi import FastAPI

from app.routes import router

app = FastAPI(title="Extrator de Dados de Compliance (CNPJ)", version="0.1.0")
app.include_router(router)
