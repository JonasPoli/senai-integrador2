# Proposal

## Why

A demonstração ao vivo e as capturas de tela do capítulo precisam de uma interface que o gerente de suprimentos consiga usar sem linha de comando. Hoje, o sistema só é acessível pela documentação da API (`/docs`) e pelo agente no terminal. Isso dificulta a apresentação (critério "Demonstração e defesa") e as figuras do capítulo.

## What Changes

- Nova tela web (Streamlit) que consome a API local. Nela, o usuário:
  - escolhe item, data de revisão, atraso e parâmetros de decisão;
  - vê a quantidade sugerida, o risco, o custo, o escalonamento, as limitações, a qualidade dos dados e as fontes.
- A tela mostra gráficos da demanda diária antes de T e da sensibilidade ao atraso.
- A tela mostra a comparação de métodos de previsão.
- Há uma aba para perguntar ao agente, com as ferramentas chamadas e a verificação dos números.
- Novo endpoint `GET /serie`: devolve a série diária (vendas, demanda tratada, saldo, ruptura) da janela anterior a T, para o gráfico.
- A tela aceita parâmetros na URL (`?item=I12&data_revisao=2026-08-24`), para abrir já calculada e permitir capturas reproduzíveis.

## Capabilities

### New Capabilities
- `tela-demonstracao`: interface web de demonstração que apresenta a decisão de reposição a partir da API.

### Modified Capabilities
- `consulta-reposicao`: inclui a consulta da série diária usada no gráfico, respeitando o corte em T.

## Impact

- Novo arquivo `tela/app.py`; novo endpoint em `api/servidor.py`.
- Dependências: `streamlit` e `altair` (gráficos).
- A tela não faz cálculos: todos os números vêm da API.
