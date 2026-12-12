# PRD: protótipo de reposição com risco e atraso

**Versão:** 1.0, de 12/12/2026. A spec correspondente está em `openspec/specs/` (mudança `prototipo-reposicao`).

## Usuário
- **Principal:** Marcos Teixeira, gerente de suprimentos, que aprova a lista de compras da semana.
- **Secundária:** Rita Albuquerque, diretora comercial, que acompanha o nível de serviço dos itens críticos.
- **Operador:** o comprador, que faz a revisão toda segunda-feira.

## Problema
A regra de compra atual é aproximada e depende da experiência do comprador. Ela não mede o risco de faltar mercadoria nem o efeito de um atraso. Os fornecedores entregam com prazos diferentes, nem sempre cumprem o prometido, e F2 e F3 entregam em partes (M01, seção 2).

## Objetivo
Em qualquer data de revisão T, para qualquer item, o protótipo deve, com a informação disponível às 08:00 de T:
1. sugerir a quantidade a pedir, com lote mínimo e múltiplo;
2. estimar o risco de ruptura no ciclo;
3. comparar o cenário base com um cenário de atraso, mostrando quantidade, risco e custo mensal de manutenção;
4. declarar as limitações e a qualidade dos dados.

## Escopo
**Dentro:**
- API GET/JSON parametrizada.
- Leitura progressiva das vendas.
- Tratamento estatístico em Python.
- Monte Carlo.
- RAG nos manuais.
- Agente com Gemini, Function Calling, MCP e skill.
- Testes.

**Fora:**
- Compor o pedido de vários itens por fornecedor (o protótipo só alerta sobre o pedido mínimo).
- Trocar de fornecedor.
- Interface gráfica.
- Integração com o ERP.

## Critérios de sucesso
| Critério | Medida |
|---|---|
| Cálculos conferidos | As quatro amostras de conferência reproduzidas com 2 casas (testes `test_conferencia.py`) |
| Sem olhar o futuro | Nenhuma venda, saldo, recebimento ou ocorrência com data ≥ T na decisão (testes de corte) |
| Parametrizável | Nenhum item, data ou limite no código; tudo vem da consulta ou de `config/parametros.toml` |
| Risco calibrado | Risco simulado médio próximo da frequência observada de ruptura nas revisões passadas |
| Números rastreáveis | 100% dos números da resposta do agente presentes no JSON das ferramentas (verificação automática) |
| Falhas honestas | API fora do ar, data após os dados, item inexistente, histórico insuficiente e pergunta sem fonte respondidos sem número inventado |
| Reprodução | Outra pessoa executa o README do zero e obtém os mesmos JSON com a mesma semente |
