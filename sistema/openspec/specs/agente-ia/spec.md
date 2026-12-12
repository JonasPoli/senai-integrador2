# agente-ia Specification

## Purpose

Responde perguntas em linguagem natural sobre a reposição, obtendo números apenas das ferramentas de cálculo e regras apenas dos manuais.

## Requirements

### Requirement: Números vêm das ferramentas
O agente MUST obter todo número da resposta de uma ferramenta (Function Calling ou MCP) e MUST registrar as chamadas feitas; ele MUST NOT calcular demanda, prazo, quantidade ou risco por conta própria.

#### Scenario: Pergunta de reposição
- **WHEN** o usuário pergunta "quanto comprar do I01 em 08/06/2026 se o fornecedor atrasar 3 dias?"
- **THEN** o agente chama a ferramenta de reposição, e a resposta repete os números devolvidos com a origem (função e manual)

### Requirement: MCP e skill
O sistema SHALL ter um servidor MCP que expõe ao menos uma ferramenta, um cliente MCP usado pelo agente e uma skill escrita pela equipe que orienta o fluxo do agente.

#### Scenario: Ferramenta via MCP
- **WHEN** o cliente MCP lista e chama `calcular_reposicao`
- **THEN** o resultado é o mesmo JSON da API

### Requirement: Falhas honestas
O agente MUST responder de forma clara quando a API estiver fora do ar, a data for posterior aos dados, o item não existir ou a pergunta não tiver fonte nos manuais.

#### Scenario: API fora do ar
- **WHEN** a API local não responde
- **THEN** o agente informa que os dados estão indisponíveis e não apresenta número

### Requirement: Chave protegida
A chave da API Gemini MUST ser lida da variável de ambiente `GEMINI_API_KEY` e MUST NOT aparecer em código, configuração, log ou resposta. Sem a chave, o agente SHALL operar em modo determinístico e avisar.

#### Scenario: Sem chave
- **WHEN** `GEMINI_API_KEY` não está definida
- **THEN** a resposta informa `modo: deterministico` e usa as mesmas ferramentas
