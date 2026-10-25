# Segurança e operação

A API não implementa autenticação nem limitação de requisições por cliente.
O limite de concorrência controla o trabalho por processo; não substitui essas
proteções. Para exposição externa, configure TLS, autenticação e rate limiting
no proxy ou gateway. O comando do README escuta apenas em `127.0.0.1`.

O extrator acessa um domínio fixo. O cliente informa somente um CNPJ numérico
validado; não pode fornecer uma URL de destino. As consultas SQL usam parâmetros.
Dados recebidos do portal são validados antes da persistência.

O SQLite contém o resultado mais recente de consultas bem-sucedidas. Proteja o
diretório com as permissões do sistema operacional e defina uma política de
backup e retenção adequada ao uso. Bancos, relatórios, arquivos `.env`, chaves
e logs são ignorados pelo Git; isso não remove arquivos já versionados.

Os logs JSON da aplicação não incluem razão social ou detalhes internos das
exceções. Os logs de acesso do Uvicorn podem incluir o CNPJ na URL. Para evitar
esse registro, inicie o servidor com `--no-access-log` e revise também os logs
do proxy. Não coloque credenciais em mensagens, commits ou exemplos.

## Dependências e CI

`requirements-dev.txt` registra as versões selecionadas. Mudanças devem passar
por `pip check`, Ruff, testes, build e auditoria. O CI audita os pacotes listados
com [pip-audit](https://github.com/pypa/pip-audit). A auditoria consulta uma base
de vulnerabilidades conhecidas e não garante ausência de falhas desconhecidas.
O navegador Chromium é instalado pelo Playwright e não é auditado pelo pip-audit.

As actions são fixadas por SHA, o token do workflow tem somente leitura e as
credenciais do checkout não são persistidas. Pull requests não recebem segredos
do projeto. Dependabot está configurado para propor atualizações semanais.

Não publique tokens, dados sensíveis ou detalhes de exploração em issues
públicas. Se disponível no repositório, use o recurso de relato privado de
vulnerabilidades do GitHub; caso contrário, combine um canal privado com o
responsável pelo projeto.
