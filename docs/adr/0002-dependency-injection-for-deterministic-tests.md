# ADR 0002: Injeção de dependência por parâmetro para testes determinísticos

- **Status:** Aceita
- **Data:** 2026-12-12

## Contexto

Chamar um modelo de linguagem real em testes automatizados torna a suíte lenta, não determinística e dependente de um serviço externo (Ollama) rodando na máquina.

## Decisão

Receber a função de chat (`chat_fn`) e o executor de ferramentas (`execute_tool`) por parâmetro em `ask_model`, `extract_tasks` e `run_agent`, testando os fluxos principais com um dublê roteirizado (`FakeChatModel`). Testes contra o modelo real ficam isolados com o marcador `@pytest.mark.ollama` fora da suíte padrão.

## Consequências

- **Positivas:** `uv run pytest` executa em menos de 1 segundo em qualquer máquina, valida casos difíceis de provocar no modelo real (JSON quebrado, ferramenta desconhecida, loop infinito) e mantém cobertura alta sem acoplar testes a mocks internos.
- **Negativas:** o comportamento real do modelo precisa ser checado periodicamente com `uv run pytest -m ollama`.
