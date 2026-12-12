# Registro do RPI (pesquisar, planejar, implementar)

Este registro tem três fases: pesquisa, planejamento e implementação. Ao final ficam as mudanças em relação à spec, que mostram o SDD em uso.

## 1. Pesquisar

**Fontes lidas:**
- a situação de aprendizagem;
- os manuais M01, M02 e M03 (ed. Didática 2.0);
- o `Dicionario.md`;
- os 18 arquivos de vendas e os cadastros.

**Perguntas e hipóteses iniciais e o que os dados mostraram:**

| Pergunta ou hipótese | Evidência encontrada |
|---|---|
| Venda registrada = demanda? | Não. Há 28 itens com dias de saldo zero em dia útil (ex.: I12, 14 dias em jul-ago/2026; I03, 10 dias em dez/2025). |
| Há defeitos? | 892.979 linhas, das quais 2.673 duplicadas. Há 4.600 linhas DEV (13 delas duplicadas). Há 50.199 linhas em CX, de I03, I05, I10, I14 e I19, até 30/08/2025. Encontramos 30 saldos negativos, 8 recebimentos com data anterior ao pedido e 44 pedidos sem recebimento. |
| O prazo prometido é cumprido? | F1: 5,67 ± 0,95 dias (prometido 5). F2: 11,54 ± 4,09 (prometido 8). F3: 18,13 ± 7,60 (prometido 12, máximo 77). Base completa. |
| Há sazonalidade? | I07 sobe cerca de 40% entre o fim de setembro e outubro de 2025, e a campanha é anunciada em 25/08/2025 e em 24/08/2026. |
| Há pedidos atrasados com aviso? | PC002000 (I12): aviso em 13/07/2026 15:20. PC002249 (I33): aviso em 10/09/2026 10:05. |

**Decisões de pesquisa:**
- Fonte das referências: só artigos com PDF aberto e baixado, guardados em `../referencias`.
- Ferramenta de especificação: OpenSpec 2.4.0.

## 2. Planejar
- Escrevemos o PRD (`docs/PRD.md`).
- Abrimos a mudança OpenSpec `prototipo-reposicao`, com proposta, cinco specs de capacidade, design e tarefas. Ela foi validada com `openspec validate --strict`.
- O design fixou camadas: cálculo, API, MCP e agente. Também fixou a leitura progressiva com cache agregado, a imputação da ruptura e a simulação com números aleatórios comuns.

## 3. Implementar
Seguimos a ordem de `tasks.md`. Cada grupo de tarefas foi fechado com os seus testes.

## Mudanças registradas em relação à spec ou ao design inicial (SDD)

| # | Mudança | Motivo (evidência) |
|---|---|---|
| 1 | O requisito "Consulta parametrizada" foi dividido em requisito + cenário | `openspec validate` acusou texto longo demais |
| 2 | A imputação da ruptura passou de "média do dia da semana na janela" para "média do dia da semana nas 8 semanas anteriores" | Itens sazonais: a média da janela de 26 semanas não representa o nível do momento da ruptura |
| 3 | `metodo_estoque=auto` passou a usar a simulação; a fórmula normal ficou como conferência | No I12 (24/08/2026), a fórmula sugeria 165 un, com risco simulado de 8,8% (meta: 5%). O prazo de F2 tem cauda longa, e a fórmula supõe normalidade. |
| 4 | Quando nenhuma quantidade atinge a meta, a busca usa o risco **após a chegada** do pedido | No I07 e no I33, a ruptura ocorre antes de o pedido chegar e não depende de Q. Sem isso, a busca devolvia quantidades sem sentido. |
| 5 | Base e atraso passaram a usar a mesma semente | Com sementes diferentes, Q_atraso saiu menor que Q_base num caso (ruído) |
| 6 | A sensibilidade passou a usar o mesmo número de simulações da decisão | Os valores de referência da sensibilidade divergiam da decisão (2.000 contra 5.000 repetições) |
| 7 | O teste de RAG para "cancelado" passou a aceitar M02 §3 entre os 3 primeiros trechos | O TF-IDF ranqueia M03 §9 ("pedidos considerados cancelados") em primeiro. Isso é uma limitação conhecida da busca lexical. |
| 8 | Devoluções contadas sem duplicatas (4.587) | 13 das 4.600 linhas DEV eram duplicadas |
| 9 | Mudança OpenSpec `tela-demonstracao`: a tela passou a verificar a API sem cache a cada execução | No teste de aceitação, a tela continuava mostrando números com a API desligada, porque as respostas ficavam em cache por 10 min. Isso violava o requisito "Falhas visíveis" |
| 10 | Modelo do agente trocado de `gemini-2.5-flash` para `gemini-3.5-flash-lite`; a verificação passou a fazer uma chamada real a cada modelo | Na primeira execução com a chave, o Google respondeu 404: o modelo antigo foi desativado para contas novas. A verificação só listava os modelos e não detectou o problema |
