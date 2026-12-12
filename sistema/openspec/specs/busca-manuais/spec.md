# busca-manuais Specification

## Purpose

Recupera trechos dos manuais M01, M02 e M03 por similaridade de embeddings, sempre com código, edição, seção e página.

## Requirements

### Requirement: Índice com origem
O sistema MUST dividir os PDFs por seção e página, gerar embeddings de cada trecho e guardar código, edição, seção e página de cada um.

#### Scenario: Trecho recuperado
- **WHEN** a pergunta é "quando um pedido é considerado cancelado?"
- **THEN** entre os três primeiros trechos está M02, seção 3, com edição e página

### Requirement: Pergunta sem fonte
O sistema MUST informar que não encontrou fonte quando a similaridade máxima ficar abaixo do limite configurado, sem inventar regra.

#### Scenario: Pergunta fora dos manuais
- **WHEN** a pergunta é "qual a previsão do tempo para amanhã?"
- **THEN** a resposta tem `encontrado: false` e uma mensagem que diz que os manuais não tratam do assunto
