# ADR 0003: Servidor MCP sobre `stdio` e contenção da pasta de notas

- **Status:** Aceita
- **Data:** 2026-12-12

## Contexto

O agente precisa acessar notas locais através do protocolo padrão MCP (`mcp 2.3.0`) sem depender de servidor HTTP aberto em porta local nem expor o resto do sistema de arquivos do usuário.

## Decisão

1. Expor as quatro operações de `lume.notes` (`list_notes`, `search_notes`, `read_note`, `add_task`) em um `MCPServer` fino que roda sobre transporte `stdio`, mantendo `stdout` reservado exclusivamente ao JSON-RPC (`RN09`).
2. Centralizar o acesso por caminho em `resolve_note_path` usando `Path.resolve().is_relative_to(...)`, bloqueando caminhos absolutos, `..`, symlinks externos e extensões diferentes de `.md` (`RN01`).
3. Não adicionar defesas contra injeção indireta ou autorização semântica por ação nesta camada (`RN10`), registrando esse limite para a demonstração do módulo 04.

## Consequências

- **Positivas:** o servidor pode ser consumido pelo Lume ou por qualquer outro host MCP compatível; a contenção de filesystem é testada em unidade e via protocolo MCP.
- **Negativas:** uma nota `.md` válida dentro da pasta ainda pode induzir o modelo a chamar `add_task`, provando que segurança de filesystem não resolve injeção indireta.
