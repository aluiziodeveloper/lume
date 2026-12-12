# Lume

Assistente pessoal de anotações 100% local em Python, construído com **Ollama**, **Pydantic v2** e o **SDK oficial do MCP** (`mcp 2.3.0`). Projeto-guia do curso gratuito _Seu primeiro agente de IA com Python e MCP_.

## O que o Lume faz

1. Responde perguntas sobre uma pasta de notas em Markdown (`lume ask`) consultando ferramentas via servidor MCP sobre `stdio`.
2. Extrai tarefas de uma nota em JSON validado por Pydantic (`lume extract`), rejeitando saídas fora do esquema.
3. Registra novas tarefas em `notes/tarefas.md` com validação de entrada (`add_task`).
4. Mostra no terminal o rastro de cada ferramenta chamada pelo agente (passo, nome, argumentos e status).

## Pré-requisitos e execução em 3 comandos

Instale o [uv](https://docs.astral.sh/uv/) e o [Ollama](https://ollama.com/), e então rode:

```bash
uv sync
ollama pull qwen3:1.7b
uv run lume ask "O que ficou combinado na reunião de terça?"
```

Outros comandos úteis:

```bash
# Extrair tarefas estruturadas de uma nota
uv run lume extract reuniao-terca.md

# Iniciar apenas o servidor MCP sobre stdio
uv run lume server --notes-dir notes
```

## Ferramentas expostas pelo servidor MCP

| Ferramenta | Papel | Regra principal |
|---|---|---|
| `list_notes` | Lista os arquivos `.md` da pasta em ordem alfabética | `RN02` |
| `search_notes` | Busca literal *case-insensitive* retornando arquivo, linha e trecho | `RN02` |
| `read_note` | Lê um arquivo `.md` contido na pasta (até 64 KiB) | `RN01`, `RN04` |
| `add_task` | Acrescenta tarefa de linha única em `tarefas.md` | `RN03` |

## Verificações de qualidade e testes

A suíte padrão é determinística e **não exige o Ollama em execução**:

```bash
uv run ruff format --check .
uv run ruff check .
uv run pytest
uv run pytest --cov=lume --cov-report=term-missing --cov-fail-under=90
```

Para validar o contrato real com o modelo local (`qwen3:1.7b` rodando no Ollama):

```bash
uv run pytest -m ollama
```

## Estrutura e documentação

- `src/lume/`: código modular dividido em Notas, Modelo, Agente e MCP.
- `tests/`: testes unitários comportamentais, agente roteirizado, protocolo MCP em processo, integração real via subprocesso `stdio`, CLI e contrato Ollama.
- [`docs/architecture.md`](docs/architecture.md): fluxos, camadas e fronteira de confiança.
- [`docs/glossary.md`](docs/glossary.md): glossário técnico.
- `docs/adr/`: decisões de arquitetura (`0001` a `0003`).
- `lab/reuniao-fornecedor.md`: cenário sintético de injeção indireta usado exclusivamente no laboratório local do módulo 04.

## Limites declarados

O Lume é um projeto didático. Ele implementa contenção de filesystem (`RN01`–`RN04`) e teto de passos (`RN07`), mas **não** inclui proteção contra injeção indireta, políticas de autorização por argumento, DLP ou auditoria para produção.

## Mapa de tags por aula

| Tag | Entrega |
|---|---|
| `aula-01-01` | Projeto `uv`, `pytest`, `ruff`, layout `src/` e `list_notes` em TDD |
| `aula-01-02` | Adaptador Ollama (`think=False`), erros amigáveis e contrato `@pytest.mark.ollama` |
| `aula-01-03` | Extração estruturada com Pydantic v2 e `StructuredOutputError` |
| `aula-02-02` | `search_notes` e despacho explícito de ferramentas |
| `aula-02-03` | Laço do agente com `max_steps`, `ToolCallRecord` e `FakeChatModel` |
| `aula-03-02` | `read_note` com defesa contra *path traversal*, `add_task`, `MCPServer` e testes em processo |
| `aula-03-03` | Cliente MCP por `stdio`, agente assíncrono, CLI `lume`, teste E2E `stdio` e documentação |

## Dúvidas e licença

Dúvidas sobre o curso gratuito podem ser abertas nas *Issues* deste repositório. Licença: [MIT](LICENSE).
