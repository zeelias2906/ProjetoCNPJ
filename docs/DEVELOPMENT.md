# Guia técnico

Execute os comandos na raiz do projeto. O código fica em `app/`, os testes
em `tests/` e o pipeline em `.github/workflows/ci.yml`.

## Ambiente de desenvolvimento

```sh
python -m venv .venv
```

Ative o ambiente com `.venv\Scripts\Activate.ps1` no PowerShell ou
`source .venv/bin/activate` no Linux e macOS. Em seguida:

```sh
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps -e .
python -m playwright install chromium
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

No Linux, use `python -m playwright install --with-deps chromium` para instalar
também as bibliotecas do navegador. No Windows, execute Uvicorn sem `--reload`
e com um único worker para preservar o suporte a subprocessos do Playwright.

## Configuração

As variáveis devem ser definidas antes de iniciar o servidor. `.env.example`
é uma referência; a aplicação não carrega arquivos `.env` automaticamente.

| Variável | Padrão | Finalidade |
| --- | --- | --- |
| `DATABASE_PATH` | `data/companies.sqlite3` | Arquivo SQLite |
| `SCRAPE_TIMEOUT_MS` | `30000` | Timeout por operação Playwright |
| `CONSULTATION_TIMEOUT_SECONDS` | `45` | Prazo da extração |
| `QUEUE_TIMEOUT_SECONDS` | `5` | Espera máxima por uma vaga |
| `MAX_CONCURRENT_QUERIES` | `2` | Consultas simultâneas por processo |
| `LOG_LEVEL` | `INFO` | DEBUG, INFO, WARNING, ERROR ou CRITICAL |

Timeouts e concorrência devem ser inteiros positivos. Configuração inválida
ou banco inacessível interrompem a inicialização. O SQLite é criado
automaticamente e aguarda bloqueios por até cinco segundos.

## Fluxo e contrato HTTP

`GET /cnpj/{cnpj}` valida o número, consulta o portal, normaliza os campos e
salva o resultado antes de responder. Cada consulta acessa o portal; não há
cache. O modelo `CompanyData`, em `app/domain.py`, é compartilhado pelas
camadas de extração, normalização e persistência.

A razão social é armazenada em maiúsculas, com acentos removidos e símbolos
substituídos por espaços. Espaços excedentes são removidos; letras ASCII e
números são preservados. Situações aceitas: ATIVA, BAIXADA, SUSPENSA, INAPTA e NULA.
Resultados inválidos são rejeitados. A chave primária CNPJ evita duplicatas.

Erros seguem o contrato abaixo. O identificador também aparece no cabeçalho
`X-Request-ID` e nos logs JSON da aplicação.

```json
{
  "detail": {"code": "portal_timeout", "message": "O portal excedeu o tempo de consulta."},
  "request_id": "identificador-da-requisicao"
}
```

| HTTP | Código | Significado |
| --- | --- | --- |
| 422 | `invalid_request` | Entrada inválida |
| 502 | `invalid_portal_data` | Resultado inválido ou divergente |
| 503 | `portal_unavailable` | Falha do portal ou navegador |
| 503 | `capacity_exceeded` | Espera por vaga excedida |
| 503 | `storage_unavailable` | Falha de persistência |
| 504 | `portal_timeout` | Prazo da operação ou extração excedido |
| 500 | `internal_error` | Falha inesperada |
| 404 / 405 | `http_error` | Rota ou método não permitido |

O contrato completo está em `/openapi.json`, com interfaces em `/docs` e `/redoc`.
A espera por vaga é separada do prazo da extração. O cancelamento é cooperativo:
a limpeza pode estender o tempo de resposta. A vaga inclui a persistência e
permanece ocupada até a thread SQLite terminar, mesmo após um cancelamento.

## Verificações

```sh
python -m pip check
python -m ruff check app tests
python -m ruff format --check app tests
python -m pytest --cov=app --cov-report=term-missing --cov-report=html --cov-report=xml
python -m pip_audit -r requirements-dev.txt --no-deps --disable-pip
python -m build
```

Chromium é obrigatório. Os testes interceptam páginas e não consultam o portal.
A cobertura inclui linhas e ramificações e exige mínimo total de 90%.
O relatório HTML fica em `htmlcov/index.html`, o XML em `coverage.xml` e os
pacotes em `dist/`.

Se o diretório temporário padrão do Windows apresentar acesso negado:

```powershell
New-Item -ItemType Directory -Path .test-runs -Force | Out-Null
$testPath = Join-Path (Get-Location) ('.test-runs/' + [guid]::NewGuid().ToString('N'))
python -m pytest --basetemp $testPath -p no:cacheprovider --cov=app --cov-report=html
```

O [CI](../.github/workflows/ci.yml) configura Linux com Python 3.11 e 3.14 e
Windows com 3.14. Verifica qualidade, testes, auditoria e build, e mantém
relatórios por 14 dias. Actions são fixadas por SHA; Dependabot propõe atualizações
semanais. A execução remota depende da publicação do workflow no GitHub.

Consulte [segurança](../SECURITY.md) e o [registro de validação](VALIDATION.md)
para orientações de operação e os limites das verificações realizadas.
