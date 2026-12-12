# qualidade-dados Specification

## Purpose

Garante que os registros de vendas, estoque, pedidos e recebimentos sejam validados, corrigidos e contados antes de qualquer cálculo, conforme o manual M03.

## Requirements

### Requirement: Leitura progressiva das vendas
O sistema MUST ler os arquivos mensais de vendas em blocos, sem carregar o conjunto completo na memória, e informar quantas linhas leu.

#### Scenario: Leitura em blocos
- **WHEN** o cache de vendas é construído
- **THEN** cada arquivo é lido em blocos de tamanho configurável e o total de linhas lidas é registrado

### Requirement: Correções de vendas
O sistema MUST remover linhas duplicadas (mesma data, nota, item, quantidade e unidade), excluir devoluções (nota `DEV`, quantidade negativa) da demanda e converter linhas em caixa (`CX`) para unidades pelo cadastro (M03, seções 2 e 3), contando cada caso.

#### Scenario: Amostra de unidades
- **WHEN** a amostra `amostra_conferencia_unidades.csv` é processada
- **THEN** o resultado é X1 = 25 e X2 = 1 em 04/08/2025; X1 = 30 e X2 = 4 em 05/08/2025; X1 = 10 e X2 = 12 em 02/09/2025

### Requirement: Correções de estoque, pedidos e recebimentos
O sistema MUST reconstituir saldos negativos a partir do último saldo não negativo, desconsiderar recebimentos com data anterior ao pedido, considerar cancelado o pedido sem recebimento vencido há mais de 45 dias e tratar como completo o pedido com 95% ou mais recebido.

#### Scenario: Recebimento antes do pedido
- **WHEN** um recebimento tem data anterior à data do pedido
- **THEN** ele não conta como mercadoria recebida nem como prazo e aparece no relatório de qualidade

### Requirement: Relatório de qualidade
Toda análise MUST apresentar linhas lidas, duplicadas removidas, devoluções, linhas em caixa convertidas, saldos negativos, recebimentos com data inválida, pedidos cancelados e dias de ruptura do item (M03, seção 9).

#### Scenario: Relatório presente
- **WHEN** qualquer consulta de reposição é atendida
- **THEN** o JSON contém o bloco `qualidade` com todos esses contadores
