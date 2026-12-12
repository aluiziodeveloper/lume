# Glossário do Lume

| Termo | Definição no projeto |
|---|---|
| **Agente** | Programa que executa um laço entre um modelo de linguagem e ferramentas até produzir uma resposta final ou atingir o limite de passos (`max_steps`). |
| **Dublê (FakeChatModel)** | Função ou classe determinística usada nos testes no lugar do Ollama para verificar o comportamento do agente sem depender de IA rodando. |
| **Envenenamento de ferramenta (tool poisoning)** | Ataque em que a descrição de uma ferramenta de um servidor MCP contém instruções ocultas para manipular o modelo. |
| **Injeção indireta** | Instrução maliciosa escondida dentro de um dado externo (como uma nota `.md`) que o modelo lê e obedece como se fosse ordem do usuário. |
| **JSON-RPC** | Protocolo leve de mensagens JSON usado pelo MCP para trocar requisições e respostas entre cliente e servidor. |
| **MCP (Model Context Protocol)** | Protocolo aberto que padroniza a comunicação entre hosts/clientes de IA e servidores de ferramentas, recursos e prompts. |
| **Path traversal** | Tentativa de escapar da pasta permitida usando `../`, caminhos absolutos ou symlinks; barrada em `resolve_note_path` (`RN01`). |
| **Rastro (trace)** | Lista imutável de `ToolCallRecord` com cada ferramenta chamada pelo agente, seus argumentos e o status da execução (`RN08`). |
| **Resposta estruturada** | Saída do modelo restringida por um JSON Schema (via parâmetro `format` do Ollama) e validada na borda com Pydantic (`RN05`). |
| **stdio** | Transporte local do MCP que troca JSON-RPC por `stdin` e `stdout`, exigindo que logs sejam escritos apenas em `stderr` (`RN09`). |
| **Tool calling** | Capacidade do modelo de solicitar a execução de uma ferramenta devolvendo nome e argumentos estruturados; a execução real acontece no código Python. |
