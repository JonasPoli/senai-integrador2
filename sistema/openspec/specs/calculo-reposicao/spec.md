# calculo-reposicao Specification

## Purpose

Calcula, com código determinístico, a demanda, o prazo efetivo, o estoque necessário, a quantidade a pedir, o risco de ruptura e o custo, no cenário base e no cenário de atraso.

## Requirements

### Requirement: Demanda censurada
O sistema MUST identificar dias de ruptura (saldo final zero em dia de funcionamento) e aplicar o tratamento escolhido (`descartar`, `incluir` ou `imputar`), informando o número de dias de ruptura na janela e o efeito na média e no desvio.

#### Scenario: Amostra de demanda
- **WHEN** a amostra de 28 dias é processada
- **THEN** a média é 16,39 com todos os dias e 19,05 sem os dias de saldo zero; os desvios são 10,71 e 8,90

### Requirement: Distribuição verificada
O sistema SHALL testar a adequação da distribuição da demanda diária (normal para alto giro; Poisson ou binomial negativa para baixo giro) e informar a escolhida e a evidência.

#### Scenario: Item de baixo giro
- **WHEN** a média diária é menor que o limite configurado
- **THEN** a resposta indica distribuição de contagem e o risco é obtido por simulação, não pela aproximação normal

### Requirement: Prazo efetivo
O sistema MUST medir o prazo efetivo de cada pedido completo até o recebimento que atingiu 95%, em dias corridos e em dias úteis, e informar média, desvio e número de prazos observados por fornecedor.

#### Scenario: Amostra de prazos
- **WHEN** a amostra de 15 prazos é processada
- **THEN** a média é 9,47 dias e o desvio 1,81 dias

### Requirement: Estoque necessário e quantidade
O sistema MUST calcular o estoque necessário para o nível de serviço (prazo mais horizonte), a necessidade líquida sobre a posição de estoque e a quantidade com lote mínimo e múltiplo arredondada para cima (M02, seção 4).

#### Scenario: Amostra de reposição
- **WHEN** a amostra de reposição é processada com a aproximação normal
- **THEN** o estoque necessário é 781,4, a necessidade 631,4 e a quantidade 640

### Requirement: Risco por simulação e sensibilidade ao atraso
O sistema MUST estimar por Monte Carlo o risco de ruptura no ciclo com a quantidade sugerida e com a do cenário base sob atraso, o custo mensal adicional de manutenção e o escalonamento quando o risco com a quantidade base sob atraso exceder duas vezes o risco máximo da classe (M02, seção 6).

#### Scenario: Escalonamento
- **WHEN** o risco com a quantidade base no cenário de atraso é maior que 2 × (1 − nível de serviço)
- **THEN** `escalonamento.gerencia` é verdadeiro e a resposta compara comprar mais com aceitar o risco

### Requirement: Comparação de previsões sem olhar o futuro
O sistema SHALL comparar métodos de previsão por origem móvel anterior a T, com MAE, RMSE, MAPE e cobertura do intervalo de 80%.

#### Scenario: Validação no tempo
- **WHEN** `GET /previsao/comparar` é chamado
- **THEN** todas as origens e os valores previstos usados são anteriores a T
