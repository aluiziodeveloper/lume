# Arquitetura do Lume

O Lume separa responsabilidades em quatro camadas claras sob `src/lume/`, permitindo testar cada peça sem depender do modelo de linguagem rodando.

## Fluxo principal (`lume ask`)

```mermaid
flowchart LR
    U["Usuário (CLI)"] --> CLI["cli.py"]
    CLI --> MC["mcp_client.py"]
    MC --> AG["agent.py"]
    AG <--> LLM["llm.py (Ollama local)"]
    MC <-->|"JSON-RPC / stdio"| MS["mcp_server.py"]
    MS --> N["notes.py (RN01-RN04)"]
    N --> FS["Pasta notes/ (.md)"]
```

## Responsabilidades por camada

| Camada | Módulos | Papel |
|---|---|---|
| **Notas** | `notes.py`, `errors.py` | Listar, buscar, ler e gravar tarefas com contenção de caminho (`RN01`–`RN04`) |
| **Modelo** | `llm.py`, `schemas.py`, `extractor.py` | Falar com o Ollama (`think=False`) e validar saídas estruturadas com Pydantic (`RN05`) |
| **Agente** | `tools.py`, `agent.py`, `cli.py` | Conduzir o laço com teto de passos, despacho explícito e rastreamento (`RN06`–`RN08`) |
| **MCP** | `mcp_server.py`, `mcp_client.py` | Expor e consumir ferramentas via protocolo padrão MCP sobre `stdio` (`RN09`) |

## Fronteira de confiança e limite declarado (`RN10`)

- `notes.py` protege o sistema de arquivos contra *path traversal*, symlinks externos, extensões não-`.md` e arquivos acima de 64 KiB.
- `agent.py` limita passos (`max_steps`) e impede execução fora da lista de ferramentas descobertas.
- **O que não existe aqui por recorte didático:** defesa contra injeção indireta, autorização por argumento, pin de ferramentas, DLP ou auditoria assinada. Uma nota `.md` válida dentro de `notes/` pode induzir o modelo a chamar `add_task`, cenário demonstrado no módulo 04.
