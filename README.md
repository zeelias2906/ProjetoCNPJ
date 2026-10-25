# Extrator de Dados de Compliance (CNPJ)

API em Python para consultar CNPJs numéricos, extrair dados cadastrais do
[CNPJ Finder](https://www.cnpjfinder.com.br/) e persistir o resultado em SQLite.
O endpoint valida o CNPJ, consulta o portal com Playwright, normaliza razão
social e situação cadastral e salva o registro antes de responder.

## Requisitos

- Python 3.11 ou superior. A matriz do CI contempla 3.11 e 3.14.
- Chromium instalado pelo Playwright.
- Acesso à internet para instalação e consultas reais ao portal.
- Diretório gravável para o SQLite.

Os testes usam páginas interceptadas em Chromium local e não consultam o portal.

## Instalação e execução

No Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps -e .
python -m playwright install chromium
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate` e execute
os mesmos comandos Python. No Linux, instale também as bibliotecas do navegador
com `python -m playwright install --with-deps chromium`.
Se a ativação estiver bloqueada no PowerShell, use `.venv\Scripts\python.exe`
no lugar de `python`, sem alterar a política do sistema.

No Windows, execute sem `--reload` e com um único worker: o Playwright precisa
de suporte a subprocessos no event loop. Para instalar apenas a aplicação,
use `python -m pip install .` em um ambiente separado e instale o Chromium.

A documentação interativa fica em <http://127.0.0.1:8000/docs>, a alternativa
ReDoc em `/redoc` e o contrato OpenAPI em `/openapi.json`.

## Consulta de CNPJ

`GET /cnpj/{cnpj}` aceita exatamente 14 dígitos ASCII, sem máscara ou espaços.
Zeros à esquerda são preservados. Comprimento, caracteres, números repetidos
e dígitos verificadores são verificados antes de abrir o navegador.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/cnpj/04252011000110'
```

Com cURL:

```sh
curl -i http://127.0.0.1:8000/cnpj/04252011000110
```

Exemplo de resposta HTTP 200 (o cadastro pode mudar no portal):

```json
{
  "cnpj": "04252011000110",
  "valido": true,
  "razao_social": "MACEDO & GUEDES LTDA",
  "situacao_cadastral": "BAIXADA"
}
```

A resposta inclui `X-Request-ID` para correlação com os logs. Razão social e
situação cadastral ficam em maiúsculas, com espaços excedentes removidos e
acentos preservados. Situações aceitas: `ATIVA`, `BAIXADA`, `SUSPENSA`, `INAPTA`
e `NULA`. Cada consulta acessa o portal; o SQLite não é usado como cache.
Salvar novamente um CNPJ atualiza a mesma linha por chave primária.
Uma falha externa não substitui os dados persistidos anteriormente.

### Erros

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
| 422 | `invalid_request` | CNPJ ou parâmetros inválidos |
| 502 | `invalid_portal_data` | Resultado incompleto, divergente ou inválido |
| 503 | `portal_unavailable` | Portal ou navegador indisponível |
| 503 | `capacity_exceeded` | Prazo de espera por uma vaga excedido |
| 503 | `storage_unavailable` | Falha ao salvar no SQLite |
| 504 | `portal_timeout` | Timeout de uma operação ou da extração |
| 500 | `internal_error` | Falha inesperada |
| 404 / 405 | `http_error` | Rota inexistente ou método não permitido |

## Configuração

Defina as variáveis no ambiente antes de iniciar o servidor. `.env.example`
é uma referência; a aplicação não carrega `.env` automaticamente.

```powershell
$env:DATABASE_PATH = 'data/companies.sqlite3'
$env:MAX_CONCURRENT_QUERIES = '2'
```

| Variável | Padrão | Finalidade |
| --- | --- | --- |
| `DATABASE_PATH` | `data/companies.sqlite3` | Arquivo SQLite |
| `SCRAPE_TIMEOUT_MS` | `30000` | Timeout por operação Playwright |
| `CONSULTATION_TIMEOUT_SECONDS` | `45` | Prazo da extração, incluindo o navegador |
| `QUEUE_TIMEOUT_SECONDS` | `5` | Espera máxima por uma vaga |
| `MAX_CONCURRENT_QUERIES` | `2` | Consultas simultâneas por processo |
| `LOG_LEVEL` | `INFO` | DEBUG, INFO, WARNING, ERROR ou CRITICAL |

Valores de timeout e concorrência devem ser inteiros positivos. Configuração
inválida ou banco inacessível interrompem a inicialização. O diretório e a
tabela são criados automaticamente; bancos em memória não são aceitos.
A persistência usa o timeout padrão SQLite de cinco segundos para bloqueios.

A espera por vaga é separada do prazo da extração. O timeout cancela o trabalho
de forma cooperativa; a limpeza dos recursos pode estender o tempo de resposta.
A vaga inclui a gravação no banco e permanece ocupada até a thread terminar,
mesmo se a consulta for cancelada. O limite vale por processo.

Os logs JSON da aplicação incluem horário UTC, evento, identificador da
requisição, status HTTP, duração e código de erro. Consulte [SECURITY.md](SECURITY.md)
para limites de exposição, dados armazenados e cuidados com logs de acesso.

## Estrutura

```text
app/
  main.py              # Aplicação, inicialização, logs e erros HTTP
  routes.py            # Endpoint de consulta
  models.py            # Contratos Pydantic
  config.py            # Variáveis de ambiente
  service.py           # Fluxo, timeout e concorrência
  validation.py        # Validação do CNPJ
  normalization.py     # Padronização dos dados
  repository.py        # Persistência SQLite
  scraping/            # Playwright, seletores e erros do portal
tests/                 # Testes unitários e de integração
.github/workflows/     # CI
```

## Qualidade e testes

```sh
python -m pip check
python -m ruff check app tests
python -m ruff format --check app tests
python -m pytest --cov=app --cov-report=term-missing --cov-report=html --cov-report=xml
python -m pip_audit -r requirements-dev.txt --no-deps --disable-pip
python -m build
```

A cobertura inclui linhas e ramificações, com mínimo total de 90%.
O relatório HTML fica em `htmlcov/index.html`; a versão XML em `coverage.xml`.
Os testes cobrem validação, normalização, fluxo HTTP, logs, falhas externas,
timeout, cancelamento, limpeza de recursos, bloqueio e concorrência SQLite.
Chromium é obrigatório: a ausência do navegador deve ser corrigida com
`python -m playwright install chromium`.

Se o diretório temporário padrão do Windows apresentar acesso negado, escolha
um diretório novo dentro do projeto:

```powershell
New-Item -ItemType Directory -Path .test-runs -Force | Out-Null
$testPath = Join-Path (Get-Location) ('.test-runs/' + [guid]::NewGuid().ToString('N'))
python -m pytest --basetemp $testPath -p no:cacheprovider --cov=app --cov-report=html --cov-report=xml
```

`requirements-dev.txt` registra as versões de execução, testes e ferramentas
de release selecionadas. Atualizações devem ser revisadas, auditadas e testadas.
O build gera wheel e distribuição fonte em `dist/`.

## Integração contínua

O workflow [CI](.github/workflows/ci.yml) é acionado em push, pull request ou
manualmente. A matriz configura Linux com Python 3.11 e 3.14 e Windows com 3.14.
Ela instala o Chromium, verifica dependências, executa Ruff e testes com cobertura,
gera distribuições e disponibiliza os relatórios por 14 dias. Um job separado
audita as versões selecionadas. Actions são fixadas por SHA e usam token somente
para leitura. Dependabot propõe atualizações semanais.

O workflow precisa estar publicado no GitHub para executar remotamente.
Sua criação local não confirma uma execução aprovada no serviço.

Os resultados e limites da validação local estão em
[docs/VALIDATION.md](docs/VALIDATION.md).

## Etapas de desenvolvimento

| Etapa | Entrega |
| --- | --- |
| Etapa 1 | Estrutura modular, FastAPI, modelos e validação de CNPJ |
| Etapa 2 | Navegação assíncrona e extração com Playwright |
| Etapa 3 | Normalização e persistência SQLite |
| Etapa 4 | Integração, erros HTTP, timeout, concorrência, logs e configuração |
| Etapa 5 | Testes de confiabilidade, Ruff e relatório de cobertura |
| Etapa 6 | Documentação, CI, revisão de dependências e segurança |

## Limites atuais

O projeto aceita somente CNPJs numéricos de 14 dígitos. A automação depende da
estrutura e disponibilidade de um portal de terceiros. Não há autenticação,
cache, migrações de banco ou garantia de atualização cadastral. O resultado
reflete o que o portal publicou no momento da consulta. Mudanças de layout,
bloqueios ou campos desconhecidos podem exigir revisão do extrator.
