# Proposal

## Why

Na revisão semanal (segunda-feira, data T), o comprador da Distribuidora Planalto decide quanto repor de cada item com uma regra aproximada, sem medir o risco de ruptura nem o efeito de um atraso do fornecedor. A diretoria quer um protótipo reproduzível que use só o que se sabia na manhã de T, siga os manuais M01, M02 e M03 e mostre quantidade, risco e custo no cenário base e com atraso.

## What Changes

- Nova API local (HTTP GET, resposta JSON) que recebe item, data da revisão, atraso a simular e parâmetros de decisão (nível de serviço, janela de histórico, método de previsão, horizonte de cobertura, tratamento da ruptura, número de simulações e semente).
- Leitura progressiva dos 18 arquivos mensais de vendas, com relatório de qualidade (M03, seção 9).
- Funções estatísticas em Python: demanda diária com correção da demanda censurada, verificação de distribuição, previsão simples comparada por origem móvel, prazo efetivo do fornecedor, estoque de segurança, quantidade com lote mínimo e múltiplo, simulação de Monte Carlo e sensibilidade ao atraso.
- Corte temporal: nada posterior a T entra na análise; datas além dos dados são recusadas.
- Busca semântica nos manuais (embeddings + RAG) com código, edição, seção e página.
- Agente com Gemini (Function Calling), servidor e cliente MCP e uma skill escrita pela equipe. Chave só por variável de ambiente.
- Testes de conferência (amostras), de aceitação (seis cenários) e de falha.

## Capabilities

### New Capabilities
- `consulta-reposicao`: contrato da API HTTP (parâmetros, respostas JSON, códigos de erro e corte temporal).
- `qualidade-dados`: validação e correção dos registros de vendas, estoque, pedidos e recebimentos, com contagem de cada correção.
- `calculo-reposicao`: demanda, distribuição, previsão, prazo, estoque de segurança, quantidade, risco simulado, custo e sensibilidade ao atraso.
- `busca-manuais`: indexação dos manuais e recuperação de trechos com a origem.
- `agente-ia`: agente com modelo de linguagem, Function Calling, MCP e skill, que só obtém números das funções de cálculo.

### Modified Capabilities
- (nenhuma: projeto novo)

## Impact

- Código novo em `sistema/` (pacote `reposicao`, `api`, `rag`, `agente`, `mcp_servidor`, `skills`, `tests`).
- Dependências: Python 3.11+, pandas, numpy, scipy, fastapi, uvicorn, httpx, mcp, google-genai, pymupdf, matplotlib, pytest.
- Dados lidos de `../dados` (caminho no arquivo de configuração versionado `config/parametros.toml`).
- Variável de ambiente `GEMINI_API_KEY` (opcional; sem ela o agente opera em modo determinístico e avisa).
