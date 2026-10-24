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
python -m playwright install chromium
python -m pytest
python -m uvicorn app.main:app
```

No Windows, use o comando acima sem `--reload` e com um único worker para
manter o suporte a subprocessos exigido pelo Playwright no event loop.

Após a integração da Etapa 4, `GET /cnpj/04252011000110` retorna dados
normalizados e persistidos (os valores dependem do cadastro atual no portal):

```json
{
  "cnpj": "04252011000110",
  "valido": true,
  "razao_social": "MACEDO & GUEDES LTDA",
  "situacao_cadastral": "BAIXADA"
}
```

Envie exatamente 14 dígitos ASCII, preservando zeros à esquerda. Entradas
com máscara, letras, espaços, dígitos repetidos ou verificadores incorretos
retornam HTTP 422. Documentação interativa em `/docs`.

## Etapa 2: consulta web

O extrator usa o formulário do [CNPJ Finder](https://www.cnpjfinder.com.br/) com
Chromium headless. Extrai razão social e situação cadastral e confere o CNPJ
do resultado. Os textos são retornados como publicados pelo portal.
A integração com a rota HTTP foi implementada na Etapa 4.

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
A integração automática entre API, extrator e banco está disponível na Etapa 4.

## Etapa 4: fluxo integrado

Cada consulta válida acessa o portal, confere o CNPJ, normaliza os dados e
insere ou atualiza o registro no SQLite antes de responder. O banco mantém
o resultado da última consulta bem-sucedida; ele não é usado como cache.
Operações SQLite são executadas em threads para não bloquear o event loop.

Configure as variáveis de ambiente antes de iniciar a aplicação. Consulte
`.env.example` como referência; o arquivo `.env` não é carregado automaticamente.

| Variável | Padrão | Finalidade |
| --- | --- | --- |
| `DATABASE_PATH` | `data/companies.sqlite3` | Arquivo SQLite |
| `SCRAPE_TIMEOUT_MS` | `30000` | Timeout de cada operação Playwright |
| `CONSULTATION_TIMEOUT_SECONDS` | `45` | Prazo da extração, incluindo abertura e fechamento do navegador |
| `QUEUE_TIMEOUT_SECONDS` | `5` | Tempo máximo de espera por uma vaga |
| `MAX_CONCURRENT_QUERIES` | `2` | Consultas simultâneas por processo |
| `LOG_LEVEL` | `INFO` | Nível dos logs JSON |

A espera por vaga é separada do prazo da extração. A persistência usa o
timeout padrão do SQLite de cinco segundos para espera por bloqueios.
O limite de concorrência inclui a persistência e vale por processo: múltiplos
workers multiplicam o total de consultas simultâneas.

As respostas incluem `X-Request-ID`. Erros têm um formato comum:

```json
{
  "detail": {
    "code": "portal_timeout",
    "message": "O portal excedeu o tempo de consulta."
  },
  "request_id": "identificador-da-requisicao"
}
```

| HTTP | Código | Situação |
| --- | --- | --- |
| 422 | `invalid_request` | Entrada inválida |
| 502 | `invalid_portal_data` | Resultado ausente, inconsistente ou inválido |
| 503 | `portal_unavailable` | Portal indisponível |
| 503 | `capacity_exceeded` | Prazo de espera por uma vaga excedido |
| 503 | `storage_unavailable` | Falha ao salvar no SQLite |
| 504 | `portal_timeout` | Prazo da extração excedido |
| 500 | `internal_error` | Falha inesperada |

Os logs JSON incluem evento, horário UTC, identificador da requisição,
status HTTP, duração e código de erro quando aplicável. Dados cadastrais e
detalhes internos das exceções não são enviados nas mensagens de erro.

## Etapa 5: testes e confiabilidade

A suíte cobre validação, normalização, fluxo HTTP, persistência, bloqueio do
SQLite, gravações concorrentes, falhas externas, timeout e cancelamento.
Os testes do extrator usam Chromium real com respostas HTML interceptadas:
não dependem da disponibilidade do CNPJ Finder nem enviam consultas ao portal.
Instale o navegador antes de executar a suíte.

```sh
python -m pip install -e ".[test]"
python -m playwright install chromium
python -m ruff check app tests
python -m ruff format --check app tests
python -m pytest --cov=app --cov-report=term-missing --cov-report=html --cov-report=xml
```

A cobertura inclui linhas e ramificações e exige no mínimo 90% no total.
O relatório navegável fica em `htmlcov/index.html` e a versão XML em
`coverage.xml`. Esses arquivos são gerados localmente e ignorados no versionamento.

Os cenários de limpeza verificam falhas na abertura e no fechamento do
navegador, timeout e cancelamento da extração. Quando uma consulta é cancelada
durante a gravação SQLite, a vaga de concorrência permanece ocupada até a
thread de persistência terminar; cancelar a coroutine não interrompe a thread.
