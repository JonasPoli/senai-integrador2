# Design

## Context

Ver proposal.md. Restrições que moldam a solução: cerca de 890 mil linhas de vendas em 18 CSV (UTF-8 com BOM, `;`, vírgula decimal); decisão na manhã de T com corte temporal estrito; prazo do fornecedor em dias corridos e demanda em dias úteis (M03, seção 7); vendas perdidas não voltam (M01, seção 1); chave Gemini nunca em arquivo.

## Goals / Non-Goals

**Goals:**
- Todo número vem de funções Python testadas; a IA interpreta, busca regras e redige.
- Reprodutibilidade: mesma consulta e mesma semente geram a mesma resposta.
- Funcionar sem a chave Gemini (modo determinístico), para que testes e evidências sejam reproduzíveis.

**Non-Goals:**
- Compor o pedido multi-item do fornecedor (o protótipo só alerta pedido mínimo, M02 seção 4).
- Propor troca de fornecedor (M02, seção 6).
- Interface gráfica além da documentação automática da API.

## Decisions

1. **Camadas.** `reposicao/` (cálculo puro) → `api/servidor.py` (FastAPI, GET/JSON) → `mcp_servidor/servidor.py` (ferramentas MCP que chamam a API por HTTP) → `agente/` (cliente MCP + Gemini Function Calling + skill). Alternativa descartada: o agente importar o pacote diretamente; perderia a falha "API fora do ar" realista e a separação de responsabilidades.
2. **Leitura progressiva com cache agregado.** Cada CSV mensal é lido com `chunksize`; as linhas são deduplicadas por arquivo (a chave inclui a data, então duplicatas nunca cruzam meses) e agregadas por dia e item com contadores de qualidade. O agregado é salvo em `cache/` e invalidado pela data de modificação dos arquivos. Cada consulta filtra o agregado por `data < T`. Alternativa: reler tudo a cada consulta (lento, ~10 s).
3. **Demanda censurada.** Dia de ruptura = dia útil com saldo final zero. Padrão `imputar`: substituir as vendas do dia pelo maior valor entre a venda registrada e a média do mesmo dia da semana nos dias sem ruptura da janela. `descartar` e `incluir` ficam disponíveis para mostrar o efeito.
4. **Distribuição.** Média diária ≥ 5 un: normal, verificada por assimetria, teste de Shapiro–Wilk e gráfico; abaixo: índice de dispersão (variância/média) escolhe Poisson (≈1) ou binomial negativa (>1,2), verificado por qui-quadrado nas frequências.
5. **Previsão.** Métodos simples: média da janela, média móvel de 4 semanas, suavização exponencial simples (α configurável), sazonal (nível recente × razão ano anterior entre o período coberto e o período recente) e média por dia da semana. `auto` escolhe o de menor MAE na origem móvel; se o item tem ocorrência `CAMPANHA_CLIENTE` válida em T e há um ano de histórico, o método sazonal é considerado.
6. **Prazo.** Prazo efetivo dos pedidos completos antes de T (último ano, configurável), em dias corridos e úteis. Pedidos em aberto entram na simulação com chegada amostrada da distribuição condicionada a ser maior que a idade do pedido; ocorrência `ATRASO_ANUNCIADO` válida desloca a chegada mínima para a data anunciada (não é confirmação, M02 seção 6).
7. **Estoque necessário.** Fórmula analítica com demanda e prazo incertos: S = d̄(L̄+R) + z·√((L̄+R)σd² + d̄²σL²), em dias úteis. Para itens de baixo giro ou quando a fórmula diverge da simulação, a quantidade oficial é a menor que leva o risco simulado ao alvo (busca sobre Q). A resposta mostra as duas.
8. **Monte Carlo.** Trajetória diária a partir de T: estoque físico inicial, chegadas dos pedidos em aberto, chegada do pedido de T após prazo amostrado (+ atraso), horizonte até a chegada do pedido da revisão seguinte (T + R + novo prazo). Demanda diária amostrada da distribuição escolhida, com fator de dia da semana e fator sazonal. Ruptura = demanda não atendida em algum dia do horizonte. Validação retrospectiva: comparar risco previsto com rupturas observadas nas revisões passadas.
9. **RAG.** PDFs divididos por seção numerada e por página (PyMuPDF), com metadados código/edição/seção/página. Embeddings Gemini (`gemini-embedding-001`) quando há chave; senão, vetor TF-IDF local (palavras + bigramas, normalização L2). Similaridade do cosseno; abaixo do limite configurado → "sem fonte".
10. **Agente.** Gemini com declarações de função (Function Calling) para as ferramentas MCP; laço de chamadas até a resposta final; skill `skills/analise-reposicao/SKILL.md` carregada como instrução de sistema. Sem chave, um roteador determinístico extrai item, data e atraso da pergunta e preenche o modelo de resposta da skill.

## Risks / Trade-offs

- [Prazos censurados por pedidos em aberto subestimam o prazo] → condicionar a chegada à idade do pedido e relatar o número de pedidos em aberto.
- [18 meses dão só um ciclo sazonal] → declarar a limitação; sazonalidade só quando houver o mesmo período no ano anterior (M02, seção 7).
- [TF-IDF é menos semântico que embeddings neurais] → limite calibrado com perguntas de teste; com chave, usa Gemini.
- [Imputação da ruptura pode superestimar] → mostrar os três tratamentos lado a lado.
