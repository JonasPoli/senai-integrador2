# Índice das fontes do capítulo CAP04

Cada fonte citada no capítulo tem o seu arquivo PDF nesta pasta. As referências seguem a NBR 6023:2018. As chamadas no texto seguem a NBR 10520:2023.

- As **páginas citadas** são as do arquivo PDF, contando a capa como p. 1.
- Os **sites** são citados como documento online, com URL e data de acesso. O PDF deles serve só como comprovante do conteúdo na data de acesso.
- Os PDFs não vão para o repositório no GitHub (ver `.gitignore`); ficam apenas nesta cópia local.

## Manuais e documentos da empresa (fictícios) — `manuais_empresa/`

| Referência (NBR 6023:2018) | Arquivo | Trechos usados |
|---|---|---|
| DISTRIBUIDORA PLANALTO S.A. **M01**: operação do centro de distribuição e dos fornecedores. Ed. didática 2.0. [*S. l.*], 2025. | `M01_Operacao_do_CD_e_Fornecedores.pdf` | seções 1 a 4, p. 2-4 |
| DISTRIBUIDORA PLANALTO S.A. **M02**: política de reposição de estoque. Ed. didática 2.0. [*S. l.*], 2025. | `M02_Politica_de_Reposicao.pdf` | seções 1 a 8, p. 2-4 |
| DISTRIBUIDORA PLANALTO S.A. **M03**: qualidade dos dados de estoque e de vendas. Ed. didática 2.0. [*S. l.*], 2025. | `M03_Qualidade_dos_Dados.pdf` | seções 2 a 9, p. 2-3 |
| Situação de aprendizagem CAP04 (enunciado do professor; não citada no corpo do capítulo) | `Situacao_de_Aprendizagem.pdf` | — |

## Artigos e relatórios — `artigos/`

| Referência (NBR 6023:2018) | Arquivo | Páginas citadas |
|---|---|---|
| CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. **Evaluating time series forecasting models**: an empirical study on performance estimation methods. arXiv:1905.11744v1, 2019. | `Cerqueira_2020_evaluation.pdf` | p. 1, 7 |
| CHOPRA, S.; REINHARDT, G.; DADA, M. **The effect of lead time uncertainty on safety stocks**. Evanston: Northwestern University, 2003. Working paper. | `Chopra_2003_leadtime.pdf` | p. 8 |
| HOU, X. *et al.* **Model Context Protocol (MCP)**: landscape, security threats, and future research directions. arXiv:2503.23278v3, 2025. | `Hou_2025_MCP.pdf` | p. 1, 5 |
| HYNDMAN, R. J.; KOEHLER, A. B. Another look at measures of forecast accuracy. **International Journal of Forecasting**, v. 22, n. 4, p. 679-688, 2006 (versão do autor). | `Hyndman_2006_accuracy.pdf` | p. 8 |
| LEWIS, P. *et al.* Retrieval-augmented generation for knowledge-intensive NLP tasks. arXiv:2005.11401v4, 2020. | `Lewis_2020_RAG.pdf` | p. 1 |
| REIMERS, N.; GUREVYCH, I. Sentence-BERT: sentence embeddings using siamese BERT-networks. arXiv:1908.10084v1, 2019. | `Reimers_2019_SBERT.pdf` | p. 1 |
| SCHICK, T. *et al.* **Toolformer**: language models can teach themselves to use tools. arXiv:2302.04761v1, 2023. | `Schick_2023_Toolformer.pdf` | p. 1 |
| SNYDER, R. D.; ORD, J. K.; BEAUMONT, A. **Forecasting the intermittent demand for slow-moving items**. Washington, DC: The George Washington University, 2011. Working paper n. 2010-003. | `Snyder_2010_intermittent.pdf` | p. 21, 25 |
| WANG, Y. *et al.* **FreshRetailNet-50K**: a stockout-annotated censored demand dataset for latent demand recovery and forecasting in fresh retail. arXiv:2505.16319v2, 2025. | `Wang_2025_FreshRetailNet.pdf` | p. 2 |
| SHENSTONE, L.; HYNDMAN, R. J. Stochastic models underlying Croston's method for intermittent demand forecasting. **Journal of Forecasting**, v. 24, p. 389-402, 2005. *(Baixado; não citado no capítulo.)* | `Shenstone_2005_Croston.pdf` | — |

As notas detalhadas sobre cada artigo, com o que foi conferido e em qual página, estão em `artigos/NOTAS_DOS_ARTIGOS.md`.

## Sites (citados como site; PDF só como comprovante) — `sites/`

| Referência (NBR 6023:2018) | Comprovante em PDF | Trecho usado |
|---|---|---|
| GOOGLE. **Function calling with the Gemini API**. [*S. l.*], [2026]. Disponível em: https://ai.google.dev/gemini-api/docs/function-calling. Acesso em: 12 dez. 2026. | `Google_2026_Gemini_function_calling_acesso_2026-12-12.pdf` | Definição: o modelo devolve a função e os parâmetros a chamar, em vez de texto |
| GOOGLE. **Embeddings**. [*S. l.*], [2026]. Disponível em: https://ai.google.dev/gemini-api/docs/embeddings. Acesso em: 12 dez. 2026. | `Google_2026_Gemini_embeddings_acesso_2026-12-12.pdf` | Embeddings para busca semântica e RAG |
| MODEL CONTEXT PROTOCOL. **Architecture overview**. [*S. l.*], [2026]. Disponível em: https://modelcontextprotocol.io/docs/learn/architecture. Acesso em: 12 dez. 2026. | `MCP_2026_architecture_acesso_2026-12-12.pdf` | Papéis de host, cliente e servidor |
| FISSION AI. **OpenSpec**: spec-driven development (SDD) for AI coding assistants. [*S. l.*]: GitHub, [2026]. Disponível em: https://github.com/Fission-AI/OpenSpec. Acesso em: 12 dez. 2026. | `FissionAI_2026_OpenSpec_acesso_2026-12-12.pdf` | Camada de especificação para combinar o que construir antes do código |
| PANDAS DEVELOPMENT TEAM. **pandas.read_csv**. [*S. l.*], [2026]. Disponível em: https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html. Acesso em: 12 dez. 2026. | `pandas_2026_read_csv_acesso_2026-12-12.pdf` | Parâmetro `chunksize`: número de linhas lidas por bloco |

## Fontes procuradas e descartadas (sem PDF obtido)

- METROPOLIS, N.; ULAM, S. The Monte Carlo method (1949).
- TASHMAN, L. Out-of-sample tests of forecasting accuracy (2000).
- NIST/SEMATECH e-Handbook of Statistical Methods.
- HYNDMAN, R. J.; ATHANASOPOULOS, G. *Forecasting: principles and practice* (só disponível em HTML).
