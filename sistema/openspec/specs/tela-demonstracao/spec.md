# tela-demonstracao Specification

## Purpose

Interface web de demonstração que apresenta ao gerente de suprimentos a decisão de reposição calculada pela API, sem fazer nenhum cálculo próprio.

## Requirements

### Requirement: Seleção dos parâmetros
A tela SHALL permitir escolher o item (lista vinda de `GET /itens`), a data de revisão, o atraso a simular e os parâmetros de decisão, e SHALL aceitar os mesmos valores pela URL.

#### Scenario: Abertura pela URL
- **WHEN** a tela é aberta com `?item=I12&data_revisao=2026-08-24&atraso_dias=7`
- **THEN** ela mostra o resultado dessa consulta sem outra ação do usuário

### Requirement: Apresentação da decisão
A tela SHALL mostrar a quantidade sugerida (base e atraso), o risco de ruptura (base, atraso com Q base e atraso com Q ajustada), o custo mensal adicional, o escalonamento, a posição de estoque e os pedidos em aberto, as limitações, a qualidade dos dados e as fontes (manual, seção e página). Os números MUST ser exatamente os do JSON da API.

#### Scenario: Escalonamento
- **WHEN** a resposta da API tem `escalonamento.gerencia = true`
- **THEN** a tela exibe um aviso de que o item vai para a lista de decisão da gerência

### Requirement: Gráficos
A tela SHALL mostrar a demanda diária da janela anterior a T, com os dias de ruptura destacados, e o risco de ruptura em função do atraso. Os eixos MUST ter grandeza e unidade.

#### Scenario: Sem dados posteriores a T
- **WHEN** o gráfico de demanda é desenhado
- **THEN** nenhuma data igual ou posterior a T aparece nele

### Requirement: Falhas visíveis
A tela MUST exibir uma mensagem clara, sem números, quando a API estiver fora do ar, a data for posterior aos dados ou o item não existir.

#### Scenario: API fora do ar
- **WHEN** a API não responde
- **THEN** a tela informa que os dados estão indisponíveis e como iniciar a API

### Requirement: Pergunta ao agente
A tela SHALL ter uma área para perguntar ao agente, mostrando a resposta, o modo (Gemini ou determinístico), as ferramentas chamadas e o resultado da verificação dos números.

#### Scenario: Pergunta sem fonte
- **WHEN** o usuário pergunta algo que os manuais não tratam
- **THEN** a tela mostra a resposta de que não há trecho correspondente
