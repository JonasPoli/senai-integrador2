# Spec Delta

## ADDED Requirements

### Requirement: Série diária para gráficos
O sistema SHALL expor `GET /serie` com `item`, `data_revisao`, `janela_dias` e `tratamento_ruptura`. A resposta tem uma linha por dia útil da janela, com vendas registradas, demanda tratada, saldo final e indicação de ruptura. Ela usa apenas datas anteriores a T.

#### Scenario: Série respeita o corte
- **WHEN** o cliente chama `GET /serie?item=I12&data_revisao=2026-08-24`
- **THEN** todas as datas da resposta são anteriores a 2026-08-24, e os 14 dias de ruptura da janela vêm marcados
