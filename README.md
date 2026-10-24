# Extrator de Dados de Compliance (CNPJ)

Dia 1: API FastAPI com validacao de CNPJ numerico. Esta etapa valida o formato
e os digitos verificadores; ainda nao consulta dados cadastrais externos.

Requer Python 3.10 ou superior.

```sh
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
python -m pytest
python -m uvicorn app.main:app --reload
```

`GET /cnpj/04252011000110` retorna:

```json
{"cnpj":"04252011000110","valido":true}
```

Envie exatamente 14 digitos ASCII, preservando zeros a esquerda. Entradas
com mascara, letras, espacos, digitos repetidos ou verificadores incorretos
retornam HTTP 422. Documentacao interativa em `/docs`.
