# Referências: reposição de estoque com estatística e IA

Todos os PDFs abaixo foram baixados em 12 dez. 2026 de fontes abertas (arXiv, sites de autores e repositórios de working papers). O texto de cada um foi extraído com `pypdf` para confirmar que se trata do documento certo.

As páginas indicadas são as **páginas do arquivo PDF** (contando a capa como p. 1). Quando a paginação impressa é diferente, isso está anotado.

Em vários casos a versão baixada é a do autor (preprint, working paper ou arXiv). A referência ABNT descreve a versão baixada, e a versão publicada aparece em nota para ser conferida antes da entrega.

---

## Lista em ABNT (NBR 6023), ordem alfabética

CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. **Evaluating time series forecasting models**: an empirical study on performance estimation methods. arXiv:1905.11744v1, 2019. Disponível em: https://arxiv.org/pdf/1905.11744. Acesso em: 12 dez. 2026. [Versão publicada: *Machine Learning*, v. 109, p. 1997-2028, 2020. Conferir volume, páginas e DOI.]

CHOPRA, S.; REINHARDT, G.; DADA, M. **The effect of lead time uncertainty on safety stocks**. Evanston: Kellogg Graduate School of Management, Northwestern University, 2003. Working paper (versão de 31 jul. 2003). Disponível em: https://www.kellogg.northwestern.edu/faculty/chopra/htm/research/lead-timejuly31-2003.pdf. Acesso em: 12 dez. 2026. [Versão publicada: *Decision Sciences*, v. 35, n. 1, p. 1-24, 2004. Conferir.]

HOU, X.; ZHAO, Y.; WANG, S.; WANG, H. **Model Context Protocol (MCP)**: landscape, security threats, and future research directions. arXiv:2503.23278v3, 7 out. 2025. Disponível em: https://arxiv.org/pdf/2503.23278. Acesso em: 12 dez. 2026.

HYNDMAN, R. J.; KOEHLER, A. B. Another look at measures of forecast accuracy. **International Journal of Forecasting**, v. 22, n. 4, p. 679-688, 2006. DOI: 10.1016/j.ijforecast.2006.03.001. Versão do autor (2 nov. 2005) disponível em: https://robjhyndman.com/papers/mase.pdf. Acesso em: 12 dez. 2026.

LEWIS, P. *et al.* Retrieval-augmented generation for knowledge-intensive NLP tasks. *In*: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS (NeurIPS 2020), 33., 2020. **Proceedings** [...]. arXiv:2005.11401v4, 2021. Disponível em: https://arxiv.org/pdf/2005.11401. Acesso em: 12 dez. 2026.

REIMERS, N.; GUREVYCH, I. Sentence-BERT: sentence embeddings using siamese BERT-networks. *In*: CONFERENCE ON EMPIRICAL METHODS IN NATURAL LANGUAGE PROCESSING (EMNLP-IJCNLP), 2019, Hong Kong. **Proceedings** [...]. arXiv:1908.10084v1, 2019. Disponível em: https://arxiv.org/pdf/1908.10084. Acesso em: 12 dez. 2026.

SCHICK, T. *et al.* **Toolformer**: language models can teach themselves to use tools. arXiv:2302.04761v1, 9 fev. 2023. Disponível em: https://arxiv.org/pdf/2302.04761. Acesso em: 12 dez. 2026. [Publicado também na NeurIPS 2023. Conferir.]

SHENSTONE, L.; HYNDMAN, R. J. Stochastic models underlying Croston's method for intermittent demand forecasting. **Journal of Forecasting**, v. 24, p. 389-402, 2005. DOI: 10.1002/for.963. Disponível em: https://robjhyndman.com/papers/croston.pdf. Acesso em: 12 dez. 2026.

SNYDER, R. D.; ORD, J. K.; BEAUMONT, A. **Forecasting the intermittent demand for slow-moving items**. Washington, DC: Research Program on Forecasting, The George Washington University, 2011. (RPF Working Paper n. 2010-003, rev. 11 mar. 2011). Disponível em: https://www2.gwu.edu/~forcpgm/2010-003.pdf. Acesso em: 12 dez. 2026. [Versão publicada: *International Journal of Forecasting*, v. 28, n. 2, p. 485-496, 2012. DOI: 10.1016/j.ijforecast.2011.03.009.]

WANG, Y. *et al.* **FreshRetailNet-50K**: a stockout-annotated censored demand dataset for latent demand recovery and forecasting in fresh retail. arXiv:2505.16319v2, 23 maio 2025. Disponível em: https://arxiv.org/pdf/2505.16319v2. Acesso em: 12 dez. 2026.

---

## Afirmações citáveis por referência (com página do PDF)

### 1. Hyndman e Koehler (2006): métricas de erro (MAE, RMSE, MAPE, MASE)
Arquivo: `Hyndman_2006_accuracy.pdf` (18 p., preprint, por isso a paginação não é a do periódico)
- **p. 7**: o erro de previsão é definido como **e_t = Y_t − F_t**, em que Y_t é o valor observado e F_t a previsão.
- **p. 8**: **MSE = mean(e_t²)**; **RMSE = √MSE**; **MAE = mean(|e_t|)**. O RMSE e o MSE "são mais sensíveis a outliers do que o MAE ou o MdAE". São medidas dependentes de escala, por isso não servem para comparar séries de escalas diferentes (p. 7).
- **p. 8**: erro percentual **p_t = 100·e_t/Y_t** e **MAPE = mean(|p_t|)**. O MAPE é "infinito ou indefinido se Y_t = 0 para qualquer t", o que inviabiliza seu uso em demanda intermitente, que tem muitos zeros.
- **p. 12**: o erro escalado é **q_t = e_t / [ (1/(n−1)) Σ_{i=2..n} |Y_i − Y_{i−1}| ]** e **MASE = mean(|q_t|)**. MASE < 1 indica um desempenho médio melhor que o da previsão ingênua de um passo calculada dentro da amostra. Na p. 15 os autores propõem que os erros escalados se tornem o padrão.

### 2. Cerqueira, Torgo e Mozetič (2019/2020): validação temporal (holdout, origem móvel e prequencial)
Arquivo: `Cerqueira_2020_evaluation.pdf` (28 p.)
- **p. 1** (resumo): a validação cruzada pode ser aplicada a séries estacionárias. Já em séries reais, com fontes de não estacionariedade, "as estimativas mais precisas são produzidas por métodos out-of-sample que preservam a ordem temporal das observações".
- **p. 3**: no procedimento out-of-sample, a série é dividida em um período de ajuste e um período de teste. Pode-se usar janela crescente ou deslizante, e Tashman recomenda aplicar essas estratégias em múltiplos períodos de teste, ou seja, em várias origens.
- **p. 4-5**: a avaliação prequencial em blocos (testar e depois treinar) pode ser feita com janela crescente (*Preq-Bls*), com janela deslizante que descarta blocos antigos (*Preq-Sld-Bls*, útil em ambientes não estacionários) ou com um bloco de intervalo (*gap*) entre treino e teste.
- **p. 7**: "ao usar uma única origem, fica-se sujeito a problemas particulares daquela origem", o que justifica a avaliação com origem móvel (*rolling origin*).

### 3. Chopra, Reinhardt e Dada (2003/2004): estoque de segurança com lead time incerto
Arquivo: `Chopra_2003_leadtime.pdf` (30 p., working paper)
- **p. 3**: o estoque de segurança depende do nível de serviço de ciclo, da incerteza da demanda, do lead time de reposição e da incerteza do lead time.
- **p. 8** (fórmula principal, atribuída a Silver e Peterson, 1985): pela aproximação normal, a demanda no lead time tem média **M = L·μ_X** e desvio-padrão **S = √(L·σ_X² + μ_X²·s_L²)**. O ponto de pedido é **ROP = M + z·S**, em que **z·S** é o estoque de segurança e F(z) = α é o nível de serviço de ciclo (CSL).
- **p. 2 e p. 5-6 (Tabela 1)**: a aproximação normal pode levar a prescrições gerenciais erradas. Abaixo de um limiar de nível de serviço (entre 0,5 e 0,7), reduzir a variabilidade do lead time pode **aumentar** o estoque de segurança, enquanto reduzir o lead time o diminui. Exemplo com lead time Gama, CSL = 0,6: o valor exato do estoque de segurança passa de 20 para 22 quando s_L cai de 5 para 4.
- **p. 6**: muitas empresas operam na prática com níveis de serviço de ciclo entre 50% e 70%, e não entre 95% e 99%. Os autores distinguem o *fill rate* (fração da demanda atendida a partir do estoque) do CSL (fração de ciclos sem ruptura).

### 4. Snyder, Ord e Beaumont (2011/2012): Poisson e binomial negativa para itens de baixo giro, simulação
Arquivo: `Snyder_2010_intermittent.pdf` (39 p.; a página impressa = página do PDF − 1)
- **p. 3** (resumo): os autores comparam as distribuições Poisson, binomial negativa e Poisson deslocada com barreira (*hurdle shifted Poisson*) em 1.046 séries mensais de peças automotivas. Concluem que o planejamento de estoque deve usar modelos dinâmicos com distribuições mais flexíveis que a Poisson tradicional.
- **p. 9**: se o número de transações por período segue Poisson e o tamanho de cada transação segue uma distribuição de série logarítmica, a demanda do período segue uma **binomial negativa**, um caso de Poisson composta.
- **p. 20-21**: a razão variância/média média dos dados é 2,3 (1,9 nas 1.046 séries), portanto há **sobredispersão** em relação à Poisson. A binomial negativa foi a melhor opção. As medidas baseadas apenas em previsão pontual, como o MASE, apontariam a previsão "tudo zero" como a melhor, o que "resultaria em estoques de segurança zero para todos os itens".
- **p. 14 e p. 24-25** (Monte Carlo): as distribuições preditivas são obtidas por simulação, com 100.000 repetições das trajetórias futuras. O nível máximo de pedido (*order-up-to level*) é ajustado por simulação até que o *fill rate* estimado atinja a meta de 90%, e a diferença em relação à demanda média no lead time é o estoque de segurança.

### 5. Shenstone e Hyndman (2005): método de Croston e demanda intermitente
Arquivo: `Shenstone_2005_Croston.pdf` (14 p.; p. 1 do PDF = p. 389 do periódico)
- **p. 1 (p. 389)**: o método de Croston é "a abordagem mais usada" para prever demanda intermitente. Ele aplica suavização exponencial simples (SES) separadamente ao tamanho da demanda não nula e ao intervalo entre demandas.
- **p. 2 (p. 390)**: a previsão é a razão **Ŷ = Z/P**, em que Z é o tamanho médio suavizado e P o intervalo médio suavizado. As hipóteses originais de Croston eram tamanhos i.i.d. normais, intervalos geométricos e independência entre os dois.
- **p. 1-2 e p. 9 (p. 397)**: qualquer modelo subjacente a Croston é não estacionário e definido em espaço contínuo que inclui valores negativos, o que é incoerente com uma demanda inteira e não negativa. Os autores sugerem modelos de contagem, como os autorregressivos de Poisson.
- **p. 2 (p. 390)**: mesmo assim, os modelos subjacentes permitem construir intervalos de previsão úteis para dimensionar o estoque de segurança.

### 6. Wang et al. (2025): demanda censurada por ruptura
Arquivo: `Wang_2025_FreshRetailNet.pdf` (13 p.)
- **p. 2**: na demanda censurada, a ruptura trunca as vendas observadas. Exemplo: uma loja sem morango às 11h registra 100 unidades vendidas para uma demanda real de 200. Modelos treinados com vendas censuradas subestimam a demanda e perpetuam rupturas, num ciclo que se autorreforça.
- **p. 2**: sem anotação explícita de ruptura, não é possível distinguir uma demanda zero verdadeira de um zero causado por falta de estoque. A agregação diária ou semanal esconde padrões intradiários.
- **p. 1** (resumo): na abordagem em dois estágios, primeiro se reconstrói a demanda latente nos períodos de ruptura e depois o modelo de previsão é treinado com a demanda recuperada. Isso melhorou a acurácia em 2,73% e reduziu o viés de subestimação de 7,37% para perto de zero. A base tem 50.000 séries loja-produto, com dados horários de 898 lojas.

### 7. Lewis et al. (2020): RAG (retrieval-augmented generation)
Arquivo: `Lewis_2020_RAG.pdf` (19 p.)
- **p. 1**: modelos de linguagem pré-treinados guardam conhecimento nos parâmetros, mas não conseguem expandir ou revisar facilmente essa memória e podem produzir "alucinações". O RAG combina memória **paramétrica** (modelo seq2seq) e **não paramétrica** (índice vetorial denso de documentos acessado por um recuperador neural).
- **p. 3**: o recuperador (DPR) é um bi-encoder, com **p(z|x) ∝ exp(d(z)ᵀ q(x))**. Buscar os k documentos mais relevantes é um problema de busca por produto interno máximo (MIPS), resolvido aproximadamente em tempo sublinear.
- **p. 4**: os documentos foram divididos em trechos de 100 palavras, totalizando 21 milhões, cada um com seu embedding em um índice FAISS. Isso serve de exemplo de *chunking* e indexação.
- **p. 7** ("index hot-swapping"): o conhecimento do RAG é atualizado apenas trocando o índice, sem retreinar o modelo, ao contrário de modelos só paramétricos.

### 8. Reimers e Gurevych (2019): embeddings de sentenças (Sentence-BERT)
Arquivo: `Reimers_2019_SBERT.pdf` (11 p.)
- **p. 1**: com BERT padrão, encontrar o par mais similar entre 10.000 sentenças exige cerca de 50 milhões de inferências (cerca de 65 horas). O SBERT gera embeddings comparáveis por **similaridade do cosseno** e reduz esse tempo para cerca de 5 segundos (p. 1-2).
- **p. 3**: o SBERT aplica uma operação de *pooling* (a padrão é a média, MEAN) sobre as saídas do BERT para produzir um embedding de tamanho fixo. O ajuste fino é feito com redes siamesas ou triplas.
- **p. 1**: o BERT original é inadequado para busca por similaridade semântica e para agrupamento, o que motiva os embeddings de sentença usados em sistemas RAG.

### 9. Schick et al. (2023): uso de ferramentas e chamada de funções em LLMs (Toolformer)
Arquivo: `Schick_2023_Toolformer.pdf` (17 p.)
- **p. 1**: LLMs têm dificuldade com funções básicas como aritmética e busca de fatos, tarefas em que modelos menores e mais simples se saem bem. O Toolformer aprende a decidir **quais APIs chamar, quando, com quais argumentos e como incorporar o resultado**, de forma autossupervisionada, usando calculadora, sistema de perguntas e respostas, buscador, tradutor e calendário.
- **p. 1**: as limitações citadas incluem a falta de acesso a informações atualizadas, a tendência a alucinar fatos e a falta de habilidade para cálculos precisos. Isso justifica delegar cálculos (por exemplo, o estoque de segurança) a ferramentas.
- **p. 2**: as chamadas candidatas são executadas e mantidas só se reduzirem a perda na previsão dos próximos tokens. O modelo, um GPT-J com 6,7 bilhões de parâmetros, supera modelos muito maiores em várias tarefas *zero-shot*.

### 10. Hou et al. (2025): Model Context Protocol (MCP)
Arquivo: `Hou_2025_MCP.pdf` (37 p.)
- **p. 1** (resumo): o MCP é um padrão aberto que define comunicação bidirecional e descoberta dinâmica entre modelos de IA e ferramentas ou recursos externos, com o objetivo de aumentar a interoperabilidade e reduzir a fragmentação.
- **p. 2**: o *function calling* (introduzido pela OpenAI em 2023) permitiu aos LLMs invocar APIs externas de forma estruturada. No fim de 2024, a Anthropic lançou o MCP, um protocolo universal para padronizar a definição, a descoberta e a invocação de ferramentas, inspirado no Language Server Protocol.
- **p. 5-6**: a arquitetura tem três componentes: **host** (aplicação de IA), **cliente** (intermediário que mantém conexão com um servidor) e **servidor**. O servidor oferece três capacidades centrais: **tools**, **resources** e **prompts**.
- **p. 1 e seção 5**: os autores definem um ciclo de vida do servidor MCP com 4 fases e 16 atividades, além de uma taxonomia de 16 cenários de ameaça à segurança. Isso é relevante para discutir os riscos de expor dados de estoque a agentes.

---

## Cobertura dos temas

| Tema | Referência(s) |
|---|---|
| Previsão de demanda | Hyndman e Koehler; Snyder et al.; Shenstone e Hyndman; Wang et al. |
| Demanda censurada por ruptura | Wang et al. (2025) |
| Estoque de segurança com demanda e lead time incertos | Chopra et al. (fórmula de S na p. 8); Snyder et al. (p. 24-25) |
| Simulação de Monte Carlo | Snyder et al. (p. 14, 24-25), aplicada a estoque; não foi obtido texto clássico (ver abaixo) |
| MAE, RMSE, MAPE, MASE | Hyndman e Koehler (2006) |
| Validação temporal (rolling origin) | Cerqueira et al. |
| Poisson e binomial negativa, baixo giro | Snyder et al.; Shenstone e Hyndman |
| RAG | Lewis et al. |
| Embeddings | Reimers e Gurevych; Lewis et al. (p. 3-4) |
| Function calling e tool use | Schick et al.; Hou et al. (p. 2) |
| MCP | Hou et al. |

---

## Tentativas sem PDF legal ou sem download (descartadas)

- **Metropolis e Ulam (1949)**, "The Monte Carlo method", *JASA*. A URL testada (williams.edu) retornou uma página HTML, e as outras cópias encontradas estão em sites de terceiros sem autorização clara. O artigo histórico de Metropolis (1987, *Los Alamos Science*) fica em library.lanl.gov e mcnpx.lanl.gov, mas a conexão com os dois servidores falhou.
- **Tashman (2000)**, "Out-of-sample tests of forecasting accuracy", *IJF*. Não há PDF aberto oficial, só cópias no Scribd, que foram descartadas. A ideia aparece citada em Cerqueira et al., p. 3 e p. 7.
- **NIST/SEMATECH e-Handbook**: a URL de PDF testada (`/handbook/pmc/pmc.pdf`) retornou HTML.
- **Hyndman e Athanasopoulos, *Forecasting: Principles and Practice***: a obra é distribuída oficialmente apenas em HTML no OTexts, e não foi encontrado um PDF oficial.
- **Babai et al. (2021, EJOR)**, sobre variância da demanda no lead time (repositório ORCA, Cardiff): o download retornou HTML.
- **Syntetos e Boylan e Croston (1972)**: não foi encontrado PDF aberto. O tema foi coberto por Shenstone e Hyndman (2005) e Snyder et al.
- **Bergmeir, Hyndman e Koo (2018)**, sobre validação cruzada em séries temporais: o PDF foi baixado e era válido, mas foi removido para manter o limite de 10 PDFs (Cerqueira et al. cobre melhor o rolling origin). Pode ser baixado em https://robjhyndman.com/papers/cv-wp.pdf.
