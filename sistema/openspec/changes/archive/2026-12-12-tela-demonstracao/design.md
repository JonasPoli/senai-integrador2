# Design

## Context

A API já entrega todos os números da decisão (ver a spec `consulta-reposicao`). Esta mudança só acrescenta uma camada de apresentação e um endpoint de série para o gráfico.

## Goals / Non-Goals

**Goals:** demonstração ao vivo e capturas reproduzíveis, abrindo a tela por URL. A tela não faz nenhum cálculo.

**Non-Goals:** autenticação, edição de dados e persistência de consultas.

## Decisions

1. **Streamlit**, e não uma página HTML na FastAPI. O Streamlit já está instalado, é Python puro (o que mantém o projeto em uma só linguagem, como pede o professor) e tem componentes prontos de métricas e abas. A alternativa (HTML + JavaScript) exigiria uma segunda linguagem.
2. **A tela consome a API por HTTP** (`httpx`), e não importa o pacote `reposicao`. Assim, a falha "API fora do ar" aparece na tela como no agente, e a regra "números vêm da API" fica verificável.
3. **Parâmetros na URL** (`st.query_params`), para que cada figura do capítulo seja reproduzida abrindo a mesma URL.
4. **Gráficos em Altair**, que vem com o Streamlit, com títulos de eixo e unidade.
5. **Cache de 10 min por consulta** (`st.cache_data`), para não repetir a simulação ao trocar de aba.

## Risks / Trade-offs

- [A sensibilidade leva alguns segundos (cerca de 18 análises)] → ela roda só quando o usuário abre a aba ou marca a opção.
- [A aba do agente inicia o servidor MCP a cada pergunta] → aceitável para a demonstração; o tempo de resposta é exibido.
