# Validação da Etapa 6

Validação local realizada em 25/10/2026, no Windows com Python 3.14.5.

| Verificação | Resultado |
| --- | --- |
| Pytest | 113 testes aprovados, sem avisos |
| Cobertura de linhas e ramificações | 100%: 300 instruções e 52 ramificações |
| Ruff e formatação | Aprovados |
| `pip check` | Nenhuma dependência incompatível |
| `pip-audit` | 56 pacotes auditados, sem vulnerabilidades conhecidas reportadas |
| Build | Wheel e distribuição fonte gerados |
| Teste do wheel | Consulta real HTTP 200, persistência SQLite e entrada inválida HTTP 422 |
| Workflow | YAML inspecionado, actions fixadas por SHA e token somente leitura |

A suíte usa Chromium com páginas interceptadas, sem consultar o portal.
O teste adicional do wheel consultou o portal real com um banco temporário.
Os relatórios completos são gerados em `htmlcov/`, `coverage.xml`,
`test-results.xml` e `audit-results.json`; os pacotes ficam em `dist/`.

Os metadados das versões selecionadas foram conferidos para Python 3.11.
As execuções Linux e Python 3.11 estão configuradas no CI, mas não foram
executadas neste ambiente local. O snapshot de dependências não contém hashes
de distribuição; as actions, por sua vez, estão fixadas por SHA.

Na entrega inicial da Etapa 6, não houve publicação por esta sessão nem execução
remota no GitHub Actions: a integração estava desconectada. Os resultados acima
descrevem aquela validação local.

## Revisão de aderência ao desafio

Após a revisão da organização do código e da limpeza dos dados, a suíte passou
com 118 testes e 100% de cobertura (308 instruções e 52 ramificações).
Os testes incluem remoção de acentos, símbolos e espaços excedentes, preservação
dos números e rejeição de campos que ficam vazios após a limpeza.
O README descreve a estratégia dos seletores DOM e o guia técnico detalha
o contrato HTTP e a configuração.
