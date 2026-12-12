# Tasks

## 1. API

- [x] 1.1 Endpoint `GET /serie` com corte em T (verificar: teste `test_serie_respeita_corte` em `tests/test_api.py`)

## 2. Tela

- [x] 2.1 `tela/app.py`: barra lateral com parâmetros e leitura pela URL; métricas da decisão; aviso de escalonamento (verificar: abrir `?item=I12&data_revisao=2026-08-24` e conferir 240 / 380 un)
- [x] 2.2 Abas: demanda (gráfico com ruptura), sensibilidade ao atraso, previsões, qualidade e fontes, agente (verificar: cada aba sem erro para os 4 itens de demonstração)
- [x] 2.3 Mensagens de falha: API fora do ar, data após os dados, item inexistente (verificar: abrir a tela com a API parada e com `data_revisao=2026-12-07`)

## 3. Evidências

- [x] 3.1 Capturas de tela em `saidas/telas/` por script reproduzível (verificar: arquivos PNG gerados)
- [x] 3.2 README com o comando para abrir a tela (verificar: seguir o passo)

## Workflow follow-up

- Arquivar com `openspec archive tela-demonstracao`.
