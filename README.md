# Extrator de Dados de Compliance (CNPJ)

API FastAPI para validação de CNPJ, com extração web assíncrona e persistência
em SQLite. O desenvolvimento é organizado em seis etapas incrementais.

## Etapa 1: estrutura e validação

A API valida o formato numérico e os dígitos verificadores do CNPJ.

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

Envie exatamente 14 dígitos ASCII, preservando zeros à esquerda. Entradas
com máscara, letras, espaços, dígitos repetidos ou verificadores incorretos
retornam HTTP 422. Documentação interativa em `/docs`.

## Etapa 2: consulta web

O extrator usa o formulário do [CNPJ Finder](https://www.cnpjfinder.com.br/) com
Chromium headless. Extrai razão social e situação cadastral e confere o CNPJ
do resultado. Os textos são retornados como publicados pelo portal.
A integração com a rota HTTP pertence à Etapa 4.

```sh
python -m playwright install chromium
python -c "import asyncio; from app.scraping.finder import consult_cnpj; print(asyncio.run(consult_cnpj('04252011000110')))"
```

Falhas de comunicação, timeout e resultados incompletos geram exceções em
`app.scraping.errors`. Navegador e contexto são fechados mesmo com falhas.
Os testes automatizados usam simulações; a consulta acima acessa o portal real
e depende de sua disponibilidade e da estrutura atual da página.

## Etapa 3: normalização e persistência

A camada de normalização converte CNPJs com máscara para 14 dígitos, preserva
zeros à esquerda e verifica os dígitos verificadores. Razão social e situação
cadastral ficam em maiúsculas, com espaços excedentes removidos e acentos
preservados. Situações aceitas: ATIVA, BAIXADA, SUSPENSA, INAPTA e NULA.
Campos vazios e situações desconhecidas são rejeitados.

O repositório SQLite cria automaticamente o diretório e a tabela. O CNPJ é a
chave primária: salvar novamente o mesmo CNPJ atualiza o registro em uma
transação, sem duplicá-lo. O arquivo padrão é `data/companies.sqlite3`.

```python
from app.repository import CompanyRepository
from app.scraping.finder import CompanyData

repository = CompanyRepository()
repository.save(CompanyData("04.252.011/0001-10", "Empresa Ltda", "Ativa"))
company = repository.get("04252011000110")
print(company)
```

`get` retorna `None` quando o CNPJ válido não está cadastrado. É possível
informar outro caminho ao construtor, por exemplo `CompanyRepository("dados.sqlite3")`.
A integração automática entre API, extrator e banco pertence à Etapa 4.
