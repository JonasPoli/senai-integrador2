# consulta-reposicao Specification

## Purpose

Define o contrato da API local que responde, por requisição HTTP GET com JSON, quanto repor de um item numa data de revisão e o que muda com um atraso do fornecedor.

## Requirements

### Requirement: Consulta parametrizada por GET
O sistema SHALL expor `GET /reposicao` com `item`, `data_revisao`, `atraso_dias`, `nivel_servico`, `janela_dias`, `metodo_previsao`, `horizonte_dias`, `tratamento_ruptura`, `n_simulacoes` e `semente`.

#### Scenario: Valores omitidos
- **WHEN** um parâmetro de decisão é omitido
- **THEN** o valor vem de `config/parametros.toml` (nível de serviço: o da classe, M02 seção 2) e aparece em `parametros` na resposta

#### Scenario: Consulta válida
- **WHEN** o cliente envia `GET /reposicao?item=I01&data_revisao=2026-06-08&atraso_dias=3`
- **THEN** a resposta tem status 200 e JSON com `parametros`, `qualidade`, `demanda`, `prazo`, `posicao_estoque`, `cenario_base`, `cenario_atraso`, `custos`, `escalonamento`, `ocorrencias`, `limitacoes` e `fontes`

#### Scenario: Mesma consulta, mesmo resultado
- **WHEN** a mesma consulta é repetida com a mesma `semente`
- **THEN** todos os números da resposta são idênticos

### Requirement: Corte temporal na data da decisão
O sistema MUST usar apenas vendas, saldos e recebimentos com data anterior a T, pedidos emitidos antes de T e ocorrências com horário de disponibilidade anterior às 08:00 de T (M02, seção 1).

#### Scenario: Data posterior aos dados
- **WHEN** `data_revisao` exige dados posteriores a 31/10/2026
- **THEN** a resposta tem status 422 e uma mensagem que informa a última data disponível

#### Scenario: Ocorrência registrada depois das 08:00
- **WHEN** uma ocorrência foi registrada às 10:05 de T
- **THEN** ela não aparece em `ocorrencias` nem altera o cálculo

### Requirement: Erros claros
O sistema SHALL responder com status e mensagem explícitos para item inexistente (404), parâmetro inválido (422) e histórico insuficiente (200 com `historico_suficiente: false` e a limitação declarada).

#### Scenario: Item inexistente
- **WHEN** `item=I99`
- **THEN** status 404 com a lista de itens válidos

### Requirement: Consultas auxiliares
O sistema SHALL expor `GET /saude`, `GET /itens`, `GET /qualidade`, `GET /previsao/comparar`, `GET /sensibilidade`, `GET /manuais/buscar` e `GET /verificacao` (retrospectiva, marcada como tal e separada da decisão).

#### Scenario: Sensibilidade
- **WHEN** o cliente chama `GET /sensibilidade?item=I07&data_revisao=2026-08-31`
- **THEN** a resposta traz quantidade, risco e custo mensal para vários atrasos, níveis de serviço, janelas e métodos

### Requirement: Série diária para gráficos
O sistema SHALL expor `GET /serie` com `item`, `data_revisao`, `janela_dias` e `tratamento_ruptura`. A resposta tem uma linha por dia útil da janela, com vendas registradas, demanda tratada, saldo final e indicação de ruptura. Ela usa apenas datas anteriores a T.

#### Scenario: Série respeita o corte
- **WHEN** o cliente chama `GET /serie?item=I12&data_revisao=2026-08-24`
- **THEN** todas as datas da resposta são anteriores a 2026-08-24, e os 14 dias de ruptura da janela vêm marcados
