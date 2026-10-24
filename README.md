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

## Dia 2: consulta web

O extrator usa o formulario do https://www.cnpjfinder.com.br/ com Chromium
headless. Extrai razao social e situacao cadastral e confere o CNPJ do resultado.
Os textos sao retornados como publicados pelo portal. A integracao com a rota
HTTP pertence ao Dia 4.

```sh
python -m playwright install chromium
python -c "import asyncio; from app.scraping.finder import consult_cnpj; print(asyncio.run(consult_cnpj('04252011000110')))"
```

Falhas de comunicacao, timeout e resultados incompletos geram excecoes em
`app.scraping.errors`. Navegador e contexto sao fechados mesmo com falhas.
Os testes automatizados usam simulacoes; a consulta acima valida o portal real
e depende de sua disponibilidade e da estrutura atual da pagina.
