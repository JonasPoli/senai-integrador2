# Reposição Planalto: protótipo de apoio à decisão (CAP04)

Este protótipo sugere, para um item e uma data de revisão T, **quanto comprar**. Ele também estima o **risco de ruptura** e mostra **o que muda se o fornecedor atrasar**. Usa só o que se sabia na manhã de T e segue os manuais M01, M02 e M03.

> Dados e manuais fictícios, criados para fins didáticos. Nenhuma conclusão vale para instalações reais.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `reposicao/` | Cálculo determinístico: leitura progressiva, qualidade (M03), demanda censurada, distribuição, previsão e origem móvel, prazo efetivo, estoque necessário, Monte Carlo, sensibilidade |
| `api/servidor.py` | API local FastAPI (HTTP GET, JSON) |
| `rag/` | Indexação dos manuais por seção e página, embeddings (Gemini ou TF-IDF local) e busca |
| `mcp_servidor/servidor.py` | Servidor MCP (stdio) com as ferramentas `calcular_reposicao`, `buscar_manuais`, `comparar_previsoes`, `analisar_sensibilidade` e `listar_itens` |
| `agente/` | Cliente MCP e agente (Gemini Function Calling + skill), com modo determinístico |
| `tela/app.py` | Tela de demonstração em Streamlit (consome a API; não calcula nada) |
| `skills/analise-reposicao/SKILL.md` | Skill escrita pela equipe e carregada como instrução do agente |
| `config/parametros.toml` | Configuração versionada: caminhos, padrões das escolhas da equipe e limites |
| `config/demonstracoes.toml` | Itens e datas das demonstrações |
| `openspec/` | Proposta, specs, design e tarefas (SDD com OpenSpec) |
| `docs/` | PRD e registro do RPI |
| `tests/` | 40 testes: conferência com as amostras, qualidade, previsão, API, RAG, MCP e agente |
| `saidas/` | Evidências (JSON) e figuras geradas por `scripts/gerar_evidencias.py` |

## Reprodução passo a passo

> **Para rodar com a chave do Gemini no terminal, siga o guia [docs/COMO_EXECUTAR.md](docs/COMO_EXECUTAR.md)**: onde colocar a chave, os comandos de cada terminal, a verificação com `scripts/verificar_gemini.py` e a solução de problemas comuns.

1. Instale o Python 3.11 ou superior (testado em 3.14.2) e as dependências:
   ```
   pip install -r requirements.txt
   ```
2. Mantenha a pasta `dados/` e a pasta `manuais/` ao lado de `sistema/`, como no pacote da atividade. Os caminhos estão em `config/parametros.toml`.
3. (Opcional) Defina a chave do Gemini **somente** na variável de ambiente. Nunca a grave em arquivo:
   - PowerShell: `$env:GEMINI_API_KEY = "<sua chave>"`
   - bash: `export GEMINI_API_KEY="<sua chave>"`

   Sem a chave, o agente usa o modo determinístico e avisa. Os embeddings usam TF-IDF local.
4. Suba a API. Na primeira execução ela lê os 18 arquivos de vendas em blocos e cria `cache/`:
   ```
   python -m uvicorn api.servidor:app --port 8000
   ```
   Documentação interativa: http://127.0.0.1:8000/docs
5. Faça uma consulta:
   ```
   curl "http://127.0.0.1:8000/reposicao?item=I12&data_revisao=2026-08-24&atraso_dias=7"
   ```
   Outros endpoints: `/saude`, `/itens`, `/qualidade`, `/previsao/comparar`, `/sensibilidade`, `/simulacao/validar`, `/manuais/buscar?pergunta=...`. Há também `/verificacao`, que é retrospectiva, usa dados posteriores a T e vem marcada como tal.
6. Pergunte ao agente. Ele inicia o servidor MCP sozinho:
   ```
   python -m agente.agente "Quanto comprar do I33 em 14/09/2026 se o fornecedor atrasar 7 dias?"
   ```
7. Abra a **tela de demonstração** (com a API no ar, em outro terminal):
   ```
   python -m streamlit run tela/app.py
   ```
   Ela abre em http://localhost:8501. Para abrir já calculada, use a URL com os parâmetros:
   `http://localhost:8501/?item=I12&data_revisao=2026-08-24&atraso_dias=7`. A tela não calcula nada: todos os números vêm da API. Para regerar as capturas de `saidas/telas/`, rode `python scripts/capturar_telas.py` (usa o Google Chrome instalado, via Playwright).
8. Rode os testes. Com a API no ar, todos executam; sem ela, os testes que dependem da API são pulados:
   ```
   python -m pytest -q
   ```
9. Gere as evidências e as figuras do capítulo:
   ```
   python scripts/gerar_evidencias.py
   ```

## Parâmetros de `/reposicao`

| Parâmetro | Significado | Padrão |
|---|---|---|
| `item` | I01 a I40 | obrigatório |
| `data_revisao` | data T (AAAA-MM-DD); usa dados até T−1 | obrigatório |
| `atraso_dias` | dias corridos a mais no prazo, no cenário de atraso | 7 |
| `nivel_servico` | probabilidade de não romper no ciclo | o da classe (M02, seção 2) |
| `janela_dias` | histórico de demanda (dias corridos) | 182 |
| `metodo_previsao` | `media`, `media_movel`, `ses`, `dia_semana`, `ingenuo_semanal`, `sazonal` ou `auto` | auto |
| `horizonte_dias` | ciclo coberto além do prazo (dias corridos) | 7 |
| `tratamento_ruptura` | `imputar`, `descartar` ou `incluir` | imputar |
| `metodo_estoque` | `simulacao` ou `normal`; `auto` usa a simulação | auto |
| `n_simulacoes`, `semente` | Monte Carlo | 5000, 2026 |

## Segurança

- A chave do Gemini é lida só de `GEMINI_API_KEY`. Ela não aparece em código, configuração, log ou resposta.
- `cache/` e `.env` estão no `.gitignore`.
- Os dados da atividade não vão para o repositório; ficam na pasta `dados/` do pacote.
