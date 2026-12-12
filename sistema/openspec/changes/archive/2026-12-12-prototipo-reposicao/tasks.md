# Tasks

## 1. Base de dados e qualidade

- [x] 1.1 Configuração versionada `config/parametros.toml` e carregamento (verificar: `pytest tests/test_config.py`)
- [x] 1.2 Leitura progressiva das vendas com deduplicação, devoluções e conversão CX→UN, cache agregado (verificar: amostra de unidades em `tests/test_conferencia.py`)
- [x] 1.3 Estoque diário, saldos negativos reconstituídos, pedidos, recebimentos inválidos, cancelamentos e pedidos em aberto (verificar: `tests/test_qualidade.py`)

## 2. Cálculo estatístico

- [x] 2.1 Calendário de dias úteis e demanda diária com tratamento da ruptura (verificar: amostra de demanda 16,39 / 19,05 / 10,71 / 8,90)
- [x] 2.2 Prazo efetivo por fornecedor (verificar: amostra de prazos 9,47 / 1,81)
- [x] 2.3 Estoque necessário e quantidade com lote e múltiplo (verificar: amostra de reposição 781,4 / 631,4 / 640)
- [x] 2.4 Distribuição verificada, previsão e comparação por origem móvel (verificar: `tests/test_previsao.py` — nenhuma origem ≥ T)
- [x] 2.5 Monte Carlo, custo, sensibilidade e escalonamento (verificar: reprodutibilidade com semente e risco decrescente em Q)

## 3. API

- [x] 3.1 Endpoints GET com JSON e erros 404/422 (verificar: `tests/test_api.py`)
- [x] 3.2 Corte temporal e recusa de datas após os dados (verificar: teste de data violada)

## 4. IA

- [x] 4.1 Índice dos manuais e busca com origem e limite "sem fonte" (verificar: `tests/test_rag.py`)
- [x] 4.2 Servidor e cliente MCP com `calcular_reposicao` e `buscar_manuais` (verificar: `tests/test_mcp.py`)
- [x] 4.3 Skill da equipe e agente com Gemini Function Calling e modo determinístico (verificar: `tests/test_agente.py`, incluindo API fora do ar)

## 5. Aceitação e evidências

- [x] 5.1 Script de evidências dos seis cenários e das variações de parâmetros, com JSON e figuras em `saidas/` (verificar: arquivos gerados)
- [x] 5.2 README com reprodução passo a passo (verificar: seguir do zero)

## Workflow follow-up

- Arquivar a mudança com `openspec archive prototipo-reposicao` para consolidar as specs em `openspec/specs/`.
