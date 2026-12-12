# ADR 0001: Modelo local no Ollama com `think=False`

- **Status:** Aceita
- **Data:** 2026-12-12

## Contexto

O Lume precisa rodar em máquinas pessoais com 8 GB de RAM e apenas CPU, sem chave de API paga nem envio de notas para fora do computador do usuário.

## Decisão

Usar o runtime local **Ollama** com o modelo `qwen3:1.7b` (licença Apache 2.0, digest `8f68893c685c`) pela biblioteca oficial `ollama` e enviar `think=False` em todas as chamadas.

## Consequências

- **Positivas:** custo zero, privacidade local, respostas em poucos segundos na CPU, suporte validado a português, saída estruturada e *tool calling*.
- **Negativas:** modelos pequenos são mais sensíveis à formulação do prompt e vulneráveis a injeção indireta, o que é tratado explicitamente como limite do projeto no módulo 04.
