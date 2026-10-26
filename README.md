# Extrator de Dados de Compliance (CNPJ)

Aplicação para consultar a razão social e a situação cadastral de empresas pelo
CNPJ. Os dados são obtidos no [CNPJ Finder](https://www.cnpjfinder.com.br/),
validados e salvos em um banco local. Uma nova consulta atualiza o registro existente.

## Requisitos

Python 3.11 ou superior e conexão com a internet. O navegador necessário à
consulta é instalado pelos comandos abaixo.

## Como executar

Abra o PowerShell na pasta do projeto e execute, nesta ordem:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pip install --no-deps -e .
.venv\Scripts\python.exe -m playwright install chromium
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Mantenha o terminal aberto enquanto usa a aplicação. Para encerrar, pressione
**Ctrl+C**. Para uso em Linux ou macOS, consulte o [guia técnico](docs/DEVELOPMENT.md).

## Como consultar

1. Acesse <http://127.0.0.1:8000/docs> no navegador.
2. Abra **GET /cnpj/{cnpj}** e clique em **Try it out**.
3. Informe um CNPJ com 14 números, sem pontos, barras ou traços.
4. Clique em **Execute** para consultar.

Exemplo de resultado:

```json
{
  "cnpj": "04252011000110",
  "valido": true,
  "razao_social": "MACEDO GUEDES LTDA",
  "situacao_cadastral": "BAIXADA"
}
```

Os registros ficam em `data/companies.sqlite3`, criado automaticamente.
Antes de salvar, a aplicação remove a máscara do CNPJ, acentos e símbolos
dos textos e padroniza letras maiúsculas e espaços.
Se a consulta falhar, verifique o número informado e a conexão com a internet.
O portal também pode estar indisponível; nesse caso, tente novamente mais tarde.

## Seletores DOM

O Playwright encontra a busca e o botão pelo papel e nome acessível
(`get_by_role`), evitando classes visuais que podem mudar. Na ficha, localiza
o título `h1` e seu cartão com o marcador `data-slot="badge"` para extrair
a situação cadastral. A consulta aguarda a navegação e a exibição do título,
confere o CNPJ da ficha e rejeita dados ausentes ou divergentes.

## Documentação

- [Guia técnico: configuração, testes e integração](docs/DEVELOPMENT.md)
- [Segurança e orientações de uso](SECURITY.md)
- [Registro de validação](docs/VALIDATION.md)

A aplicação aceita apenas CNPJs numéricos. As informações dependem do cadastro
publicado pelo portal e podem mudar. O acesso é local; consulte as orientações
de segurança antes de disponibilizar o serviço para outras pessoas.
