# Quanto comprar de cada peça e o que muda se o fornecedor atrasar?

**Autores e contribuições.** Jonas Ernesto Poli: [papel a preencher]. Wellington Fabio Cervini: [papel a preencher]. Savana Danuza Zama: [papel a preencher]. Todos participaram da revisão final.

**Professores.** Eliane Crescenti e Paulo Rodolpho.

**Resumo.** Toda segunda-feira, o comprador da Distribuidora Planalto decide quanto repor de 40 itens comprados de três fornecedores. Faz isso com uma regra aproximada, que não mede o risco de faltar mercadoria nem o efeito de um atraso. Nosso objetivo foi construir um protótipo que, com a informação disponível na manhã da revisão, sugira a quantidade a pedir, estime o risco de ruptura no ciclo e compare o cenário base com um cenário de atraso. O método trata a demanda censurada pelos dias sem estoque, mede o prazo efetivo de cada fornecedor e compara seis previsões por origem móvel. Combina demanda e prazo numa simulação de Monte Carlo e busca a menor quantidade que atende ao nível de serviço da classe. Uma API local, um servidor MCP e um agente com skill expõem os cálculos e citam os manuais. No item I12, com 14 dias de ruptura na janela, a fórmula normal sugeria 165 un, com risco simulado de 8,8 %; o sistema sugere 240 un, com risco de 4,9 %, dentro da meta de 5 %. Com 7 dias de atraso, os quatro itens analisados vão para a gerência. A principal limitação é ter um único ciclo sazonal no histórico.

**Palavras-chave.** reposição de estoque; demanda censurada; prazo do fornecedor; simulação de Monte Carlo; geração aumentada por recuperação.

## 1. Contexto e pergunta de decisão

### 1.1 A situação industrial

A Distribuidora Planalto S.A. é uma empresa fictícia, criada para esta atividade. Ela revende peças e materiais de manutenção a fábricas da região, a partir de um único centro de distribuição (CD). O CD funciona de segunda a sábado, exceto feriados (M01, 2025, seção 1, p. 2). São 40 itens ativos, divididos pela curva ABC: oito de classe A (alto giro e alto valor), doze de classe B e vinte de classe C, de baixo giro (M01, 2025, seção 1, p. 2). Três fornecedores atendem a empresa, com prazos prometidos de 5, 8 e 12 dias corridos. Os fornecedores F2 e F3 podem entregar um pedido em partes (M01, 2025, seção 2, p. 2).

O cliente industrial espera a peça no mesmo dia ou no seguinte. Se ela falta, a linha do cliente para e a venda perdida não volta: não há reserva nem entrega futura (M01, 2025, seção 1, p. 2). Do outro lado, estoque parado custa 24 % do custo unitário por ano (M02, 2025, seção 5, p. 3).

### 1.2 A decisão a ser apoiada e o custo de errar

A revisão acontece toda segunda-feira, numa data que chamamos de T. Só valem para a decisão as vendas, os saldos e os recebimentos até o dia anterior, os pedidos emitidos antes de T e as ocorrências registradas antes das 08:00 de T (M02, 2025, seção 1, p. 2). O pedido emitido em T precisa sustentar o item até a chegada do pedido da revisão seguinte, emitido 7 dias depois (M02, 2025, seção 1, p. 2).

A decisão pode errar para os dois lados. Se a equipe compra pouco, ocorre **ruptura**: faltar mercadoria para atender clientes antes da próxima entrega. Cada unidade não vendida custa a margem perdida mais 50 % de efeito sobre o cliente (M02, 2025, seção 5, p. 3). Se compra muito, imobiliza capital, espaço e corre risco de obsolescência. A empresa equilibra esses dois erros com o **nível de serviço**: a probabilidade de atender toda a demanda entre a emissão do pedido e a chegada da reposição seguinte. O nível é de 98 % para a classe A, 95 % para a B e 90 % para a C (M02, 2025, seção 2, p. 2).

A pergunta de decisão deste capítulo é: *na revisão T, quanto comprar de um item para atingir o nível de serviço da sua classe? Qual risco de ruptura essa quantidade carrega? E quanto mudam a quantidade, o risco e o custo se o fornecedor atrasar?*

### 1.3 Objetivo do capítulo e contribuição para o tema do livro

O objetivo é apresentar um protótipo que responde a essa pergunta para qualquer item e qualquer data, e permitir que outra equipe o reproduza. A contribuição para o tema do livro está na divisão de papéis. O código determinístico faz todo o tratamento estatístico. A inteligência artificial (IA) interpreta a pergunta, recupera as regras nos manuais e redige a resposta, sem nunca produzir um número próprio.

## 2. Fundamentos estatísticos e computacionais

### 2.1 Do problema às grandezas

A grandeza que responde a "quanto comprar" é a **demanda durante a cobertura**. A cobertura é o tempo entre T e a chegada do pedido da revisão seguinte: o prazo do fornecedor mais o ciclo de revisão. Duas variáveis incertas a compõem.

A primeira é a **demanda diária**: o que os clientes quiseram comprar em um dia útil. Ela é diferente das **vendas registradas**, que mostram o que a empresa conseguiu vender. As duas coincidem quando há estoque. Quando o item acaba, as vendas caem para zero, mas a demanda continua e não aparece em nenhum arquivo (M03, 2025, seção 6, p. 3). Chamamos esse fenômeno de **demanda censurada**.

A segunda é o **prazo efetivo**: os dias corridos entre a data do pedido e o recebimento que completou ao menos 95 % da quantidade (M01, 2025, seção 2, p. 3).

A quantidade média não basta. Se comprássemos só a média da demanda na cobertura, faltaria mercadoria em cerca de metade dos ciclos. A incerteza entra pelo **estoque de segurança**: a parcela acima da média que leva a probabilidade de atender toda a demanda ao nível de serviço da classe. A **posição de estoque** é o saldo físico mais o que ainda falta receber dos pedidos em aberto (M02, 2025, seção 3, p. 2). Ela é comparada com o **estoque necessário**, e a diferença, ajustada a lote mínimo e múltiplo de embalagem, é a quantidade a pedir (M02, 2025, seção 4, p. 3).

### 2.2 Medidas estatísticas escolhidas

**Demanda diária com ruptura.** Chamamos de **dia de ruptura** o dia útil com saldo final zero (M03, 2025, seção 4, p. 2). Nesse dia, a venda registrada é só um limite inferior da demanda. Wang *et al.* (2025, p. 2) descrevem o mesmo efeito: modelos treinados com vendas censuradas subestimam a demanda e realimentam as rupturas. Consideramos três tratamentos.

- **Incluir**: usa a venda registrada mesmo nos dias de ruptura. Puxa a média para baixo.
- **Descartar**: remove os dias de ruptura da série.
- **Imputar**: é o padrão do sistema. Substitui a demanda do dia de ruptura pela equação (1).

$$ d̂_t = max( v_t ; m_w(t) )    (1)

Em (1), d̂_t é a demanda estimada no dia t (un); v_t é a venda registrada no dia t (un); m_w(t) é a média das vendas nos dias sem ruptura do mesmo dia da semana, nas 8 semanas anteriores a t (un).

Escolhemos imputar porque o método mantém o número de dias da série, o que preserva o padrão semanal. Também respeita a venda que de fato ocorreu e usa um nível local, adequado a itens sazonais. Descartar foi a alternativa considerada: dá médias próximas, mas remove justamente os dias de maior pressão. A Tabela 1 resume as escolhas. A média e o desvio-padrão amostral da demanda diária seguem as definições usuais, em (2).

$$ d̄ = (1/n)·Σ d_t ;   s_d = √( Σ (d_t − d̄)² / (n − 1) )    (2)

Em (2), n é o número de dias úteis da janela, d̄ é a demanda média (un/dia útil) e s_d é o desvio-padrão amostral (un/dia útil).

**Distribuição da demanda.** Itens de alto giro e de baixo giro não se comportam da mesma forma. Para média de 5 un/dia útil ou mais, testamos a aproximação normal pela assimetria e pelo teste de Shapiro–Wilk. Abaixo disso, a demanda é uma contagem com muitos zeros. Nesse caso, usamos o **índice de dispersão**, ID = s_d²/d̄, para escolher entre Poisson (ID próximo de 1) e binomial negativa (ID > 1,2, sobredispersão), com parâmetros dados em (3).

$$ r = d̄² / (s_d² − d̄) ;   p = d̄ / s_d²    (3)

Em (3), r é o parâmetro de forma e p a probabilidade de sucesso da binomial negativa (adimensionais). Snyder, Ord e Beaumont (2011, p. 21) concluíram que distribuições com sobredispersão, com a binomial negativa como melhor opção, preveem melhor a demanda de itens de giro lento que a Poisson. Conferimos a adequação com o teste qui-quadrado nas frequências observadas.

**Prazo efetivo.** Para cada pedido completo antes de T, o prazo efetivo é L_j = data do recebimento que completou 95 % − data do pedido (dias corridos). Calculamos também a versão em dias úteis, porque a demanda é medida em dias úteis (M03, 2025, seção 7, p. 3). Pedidos em aberto não têm prazo efetivo. Incluí-los com o prazo "até hoje" enviesaria a média para baixo (M03, 2025, seção 5, p. 2). Por isso, eles entram só na simulação, condicionados à idade.

**Estoque necessário pela fórmula normal.** Com demanda e prazo independentes, a demanda na cobertura tem média e desvio dados por (4) e (5). Chopra, Reinhardt e Dada (2003, p. 8) apresentam essas expressões para a demanda no prazo, com base em Silver e Peterson (1985 apud Chopra; Reinhardt; Dada, 2003, p. 8). Acrescentamos o ciclo R ao prazo.

$$ μ_D = d̄ · (L̄ + R)    (4)
$$ σ_D = √( (L̄ + R)·s_d² + d̄²·s_L² )    (5)
$$ S = μ_D + z·σ_D ;   SS = z·σ_D    (6)

Os símbolos de (4) a (6) são:

- μ_D e σ_D: média e desvio da demanda na cobertura (un);
- L̄ e s_L: média e desvio do prazo efetivo (dias úteis);
- R: ciclo coberto, ou seja, os dias úteis entre T e T + 7 dias corridos;
- z: quantil da normal padrão para o nível de serviço (z = 2,054 para 98 %, 1,645 para 95 % e 1,282 para 90 %);
- S: estoque necessário (un);
- SS: estoque de segurança (un).

O termo d̄²·s_L² mostra por que considerar só a incerteza da demanda subestima o risco quando o prazo varia muito. É o caso de F2 e F3.

**Quantidade a pedir.** Com posição de estoque P, a quantidade é dada por (7) (M02, 2025, seção 4, p. 3).

$$ Q = 0, se S − P ≤ 0;   Q = m · ⌈ max(S − P ; lote) / m ⌉, caso contrário    (7)

Em (7), Q é a quantidade pedida (un), lote é o lote mínimo do item (un) e m é o múltiplo de embalagem (un).

**Simulação de Monte Carlo.** A fórmula (6) supõe demanda na cobertura normal e chegada do pedido no prazo médio. Os dados contrariam as duas hipóteses em vários itens. Por isso, a quantidade oficial vem de uma simulação que percorre o ciclo dia a dia. Em cada uma das N = 5.000 repetições:

1. o estoque inicial é o saldo físico do último dia antes de T;
2. cada pedido em aberto chega após um prazo sorteado entre os prazos observados compatíveis com a idade do pedido (se houver atraso anunciado, a chegada não ocorre antes da data anunciada);
3. o pedido de T chega após um prazo sorteado;
4. o ciclo termina quando chega o pedido da revisão seguinte;
5. a demanda de cada dia útil é sorteada da distribuição escolhida, com o fator do dia da semana;
6. a venda não atendida é perdida.

O **risco de ruptura** é estimado por (8).

$$ p̂ = (1/N) · Σ 1{ houve demanda não atendida no ciclo n } ;   EP(p̂) = √( p̂(1 − p̂)/N )    (8)

Em (8), p̂ é o risco estimado (proporção) e EP é o erro-padrão. Para p̂ = 0,05 e N = 5.000, EP = 0,003, ou cerca de ±0,6 ponto percentual com 95 % de confiança. A quantidade sugerida é o menor Q, já com lote e múltiplo, cujo risco simulado fica abaixo de 1 − nível de serviço.

Usamos os mesmos sorteios para todos os valores de Q (**números aleatórios comuns**). Assim, o risco cai de forma monótona com Q e a busca binária é estável. Snyder, Ord e Beaumont (2011, p. 25) também recorrem à simulação porque a distribuição da demanda futura não tem forma analítica conhecida.

**Sensibilidade ao atraso.** O cenário de atraso soma A dias corridos a todo prazo ainda não cumprido: pedidos em aberto, pedido de T e pedido seguinte. Medimos três riscos:

- o risco com a quantidade do cenário base;
- o risco com a quantidade ajustada ao atraso;
- o custo mensal adicional de manutenção, dado por (9).

$$ ΔC = (Q_atraso − Q_base) · c · i / 12    (9)

Em (9), ΔC é o custo adicional (R$/mês), c é o custo unitário (R$/un) e i = 0,24 é a taxa anual de manutenção (M02, 2025, seção 5, p. 3). O item vai para a gerência quando o risco com Q_base sob atraso supera 2 × (1 − nível de serviço) (M02, 2025, seção 6, p. 3).

**Tabela 1: escolhas estatísticas e justificativas**

| Pergunta que a medida responde | Medida escolhida | Alternativa considerada | Por que escolhemos |
|---|---|---|---|
| Qual é a demanda diária, descontados os dias de ruptura? | Imputação pela média local do mesmo dia da semana (1) | Descartar os dias de ruptura; incluir as vendas como estão | Mantém o padrão semanal e o nível local; incluir subestima (Tabela 5) |
| Que distribuição descreve a demanda? | Normal (≥ 5 un/dia), verificada; Poisson ou binomial negativa pelo índice de dispersão | Normal para todos | O I33 (classe C) tem 75,5 % de dias com zero e sobredispersão; a normal põe probabilidade em vendas negativas |
| Quanto o fornecedor leva de verdade? | Prazo efetivo até 95 % recebido, distribuição empírica | Prazo prometido | F2 e F3 cumprem o prometido em 24 % e 22 % dos pedidos (seção 5.1) |
| Qual o estoque para o nível de serviço? | Menor Q com risco simulado ≤ meta; fórmula (6) como conferência | Fórmula normal (6) | A fórmula ignora a cauda longa do prazo e o estado dos pedidos em aberto (seção 5.2) |
| Qual o risco se o fornecedor atrasar? | Monte Carlo com prazo + A dias e mesmos sorteios | Recalcular só a fórmula com L̄ + A | Mostra o risco antes da chegada, que nenhuma quantidade corrige |
| Que previsão usar? | Menor MAE por origem móvel; sazonal se houver campanha e um ano de histórico | Escolher um método fixo | Os métodos acertam de forma diferente em cada item (Tabela 9) |

Fonte: elaborada pelos autores.

### 2.3 Cálculo manual e conferência em Python

As quatro amostras de conferência são independentes dos dados da empresa. Fizemos cada cálculo à mão e depois em Python.

**Demanda (28 dias).** A soma das vendas é 459 un, então a média nos 28 dias é 459/28 = 16,39 un/dia. Oito dias têm saldo final zero; a venda total nesses dias é 25 + 2 + 0 + 0 + 0 + 2 + 28 + 21 = 78 un. Nos outros 20 dias, a média é (459 − 78)/20 = 381/20 = 19,05 un/dia. Incluir os dias de ruptura reduziu a média em 14 %. O desvio-padrão amostral cai de 10,71 para 8,90 un/dia, porque os zeros censurados aumentam a dispersão artificialmente.

**Prazos (15 pedidos).** A soma dos prazos é 142 dias, e a média é 142/15 = 9,47 dias. O desvio amostral é 1,81 dias.

**Unidades.** X1 tem 10 un/caixa. Em 04/08/2025, as linhas são 2 CX e 0,5 CX, o que dá 2 × 10 + 0,5 × 10 = 25 un; X2 vendeu 1 un. Em 05/08/2025, X1 vendeu 3 × 10 = 30 un e X2 vendeu 4 un. Em 02/09/2025, já em UN, X1 vendeu 10 un e X2, 12 un.

**Reposição.** A cobertura é de 8 + 7 = 15 dias úteis. Por (4), μ_D = 40 × 15 = 600 un. Por (5), σ_D = √(15 × 12² + 40² × 2,5²) = √(2.160 + 10.000) = √12.160 = 110,27 un. Por (6), S = 600 + 1,645 × 110,27 = 781,4 un. A necessidade é 781,4 − 150 = 631,4 un. Por (7), Q = 10 × ⌈631,4/10⌉ = 640 un, acima do lote de 100 un.

O trecho a seguir é a função que aplica (7). O teste também cobre o exemplo do M02: com lote de 130 un e múltiplo de 5 un, uma necessidade de 115 un gera um pedido de 130 un, e uma de 142 un gera um de 145 un (M02, 2025, seção 4, p. 3).

```
def quantidade_pedido(necessidade, lote_minimo, multiplo):
    if necessidade <= 0:
        return 0                                 # posição já cobre: não pede
    q = max(necessidade, lote_minimo)            # nunca abaixo do lote mínimo
    return int(math.ceil(round(q / multiplo, 9)) * multiplo)  # sobe ao múltiplo
```

O `round(..., 9)` evita que um erro de ponto flutuante, como 64,0000000001, suba um múltiplo a mais. A Tabela 2 compara os resultados. Não houve diferença em nenhuma medida.

**Tabela 2: conferência dos cálculos na amostra**

| Medida | Cálculo manual | Resultado em Python | Diferença |
|---|---|---|---|
| Média de vendas, 28 dias (un/dia) | 16,39 | 16,39 | 0 |
| Média, 20 dias com saldo positivo (un/dia) | 19,05 | 19,05 | 0 |
| Desvio amostral, 28 dias / 20 dias (un/dia) | 10,71 / 8,90 | 10,71 / 8,90 | 0 |
| Prazo médio; desvio (dias) | 9,47; 1,81 | 9,47; 1,81 | 0 |
| X1 e X2 em 04/08, 05/08 e 02/09/2025 (un) | 25 e 1; 30 e 4; 10 e 12 | 25 e 1; 30 e 4; 10 e 12 | 0 |
| Desvio da demanda na cobertura (un) | 110,27 | 110,27 | 0 |
| Estoque necessário (un) | 781,4 | 781,4 | 0 |
| Necessidade líquida; quantidade (un) | 631,4; 640 | 631,4; 640 | 0 |

Fonte: amostras de conferência; teste `tests/test_conferencia.py` (8 casos aprovados).

### 2.4 Qualidade dos dados e exclusões

Cada regra de qualidade existe para evitar um erro de conclusão específico. As regras aplicadas são estas:

- **Linhas duplicadas:** mesma data, nota, item, quantidade e unidade (M03, 2025, seção 2.1, p. 2). Mantemos uma linha. Sem isso, a demanda é inflada. O mesmo item em notas diferentes no mesmo dia não é duplicata.
- **Devoluções:** linhas com nota `DEV` e quantidade negativa. Não reduzem a demanda, porque o cliente demandou e a empresa vendeu (M03, 2025, seção 2.2, p. 2). São contadas à parte.
- **Linhas em caixa:** até 30/08/2025, alguns itens têm linhas em CX. Multiplicamos pelas unidades por caixa do cadastro (M03, 2025, seção 3, p. 2). Sem a conversão, surgiria um falso salto de demanda em setembro de 2025 (seção 3.2).
- **Saldo negativo:** é erro de registro. Usamos o último saldo não negativo, somamos os recebimentos e subtraímos as vendas posteriores (M03, 2025, seção 4, p. 2). Sem isso, a posição de estoque fica errada.
- **Recebimento com data anterior à do pedido:** é erro de digitação. Não entra no prazo nem conta como mercadoria recebida (M03, 2025, seção 5, p. 2). Sem isso, o prazo seria negativo e o pedido pareceria completo.
- **Pedido sem recebimento e vencido há mais de 45 dias:** é considerado cancelado e sai da posição (M02, 2025, seção 3, p. 2). Sem isso, a posição contaria mercadoria que não virá.
- **Dias de ruptura e feriados:** só dias úteis entram na série (M03, 2025, seção 7, p. 3). Domingos e feriados repetem o saldo e não têm venda; contá-los como zero baixaria a média.

### 2.5 Previsão, incerteza, risco e custo

Comparamos seis métodos simples de previsão:

- **média** da janela;
- **média móvel** das últimas 4 semanas;
- **suavização exponencial simples**, dada por (10);
- **média por dia da semana**;
- **ingênuo semanal**: repete o mesmo dia da semana anterior;
- **sazonal**, dado por (11).

$$ ℓ_t = α·y_t + (1 − α)·ℓ_{t−1}    (10)
$$ F = ℓ_4sem · ( ȳ_ano anterior, período coberto / ȳ_ano anterior, 4 semanas antes )    (11)

Em (10), ℓ_t é o nível suavizado (un/dia útil), y_t é a demanda do dia (un) e α = 0,2 é a constante de suavização. Em (11), F é a previsão (un/dia útil) e ℓ_4sem é a média das últimas 4 semanas (un/dia útil). A razão compara, no ano anterior, as mesmas datas do período coberto (deslocadas 364 dias, para manter o dia da semana) com as 4 semanas anteriores. O método sazonal só é válido com um ano de histórico do mesmo período (M02, 2025, seção 7, p. 4).

Para comparar os métodos sem olhar o futuro, usamos **validação por origem móvel**. Para cada origem T − 7, T − 14, ..., até 12 origens, cada método prevê a demanda média dos dias úteis da cobertura, usando só dados anteriores à origem. Descartamos as origens cujo período previsto alcançaria T. Uma divisão aleatória entre treino e teste misturaria passado e futuro. Cerqueira, Torgo e Mozetič (2019, p. 1) mostram que, em séries não estacionárias, as melhores estimativas vêm de métodos que preservam a ordem temporal. Também observam que uma única origem expõe o resultado às particularidades daquela origem (Cerqueira; Torgo; Mozetič, 2019, p. 7). As medidas de erro estão em (12).

$$ MAE = média|e_k| ;   RMSE = √(média e_k²) ;   MAPE = média|100·e_k / y_k| ;   e_k = y_k − F_k    (12)

Em (12), y_k é a demanda média observada no período previsto na origem k (un/dia útil), F_k é a previsão (un/dia útil) e e_k é o erro (un/dia útil). O RMSE é mais sensível a erros grandes que o MAE. O MAPE fica infinito ou indefinido quando y_k = 0, o que o torna inadequado para demanda intermitente (Hyndman; Koehler, 2006, p. 8). Por isso, escolhemos o método pelo MAE e mostramos o MAPE só como referência. A **cobertura** é a fração de origens em que o total observado caiu dentro do intervalo de 80 % (previsão·h ± 1,2816·s_d·√h, em que h é o número de dias previstos).

**Os dois erros da decisão e o custo.** O nível de serviço fixa quanto risco de comprar pouco a empresa aceita. A simulação mede os dois lados desse equilíbrio:

- o **estoque médio** no ciclo, que gera o custo de manutenção (Ī × c × i/12, em R$/mês);
- as **unidades perdidas**, que geram o custo de ruptura (unidades perdidas × 1,5 × margem, em R$) (M02, 2025, seção 5, p. 3).

O custo de emitir um pedido (R$ 90) não muda com a quantidade, porque a revisão é semanal e há no máximo um pedido por item por semana. Por isso, ele não altera a escolha de Q.

**O que a falta de histórico muda.** Abaixo de 40 dias úteis na janela, o sistema marca `historico_suficiente: false` e declara a sugestão como indicativa. Com menos de um ano de histórico do período coberto, o método sazonal é recusado e a limitação aparece na resposta.

### 2.6 Conceitos de programação e IA no projeto

A Tabela 3 define cada conceito e mostra onde ele aparece no fluxo. Um **modelo de linguagem** (LLM) não é confiável para aritmética: Schick *et al.* (2023, p. 1) observam que esses modelos têm dificuldade com aritmética e consulta a fatos, em que modelos muito menores se saem melhor. Por isso, o modelo de linguagem só aciona ferramentas. Na **chamada de funções** (*Function Calling*), o modelo, em vez de responder com texto, indica qual função chamar e com quais parâmetros, e o programa a executa (Google, [2026a]).

O **RAG** combina a memória do modelo com um índice externo de documentos, consultado a cada pergunta (Lewis *et al.*, 2020, p. 1). Isso permite responder com a regra escrita e a sua origem. **Embeddings** são vetores que representam o sentido de um texto. Textos parecidos ficam próximos, e a proximidade é medida pela similaridade do cosseno (Reimers; Gurevych, 2019, p. 1). A API Gemini oferece modelos de embeddings para busca semântica e classificação (Google, [2026b]). O **MCP** (*Model Context Protocol*) é um padrão aberto de comunicação e descoberta de ferramentas entre modelos de IA e sistemas externos (Hou *et al.*, 2025, p. 1). A arquitetura tem *host*, cliente e servidor, e o servidor oferece ferramentas (Hou *et al.*, 2025, p. 5). Na especificação oficial, o *host* é a aplicação de IA que coordena os clientes; cada cliente mantém a conexão com um servidor, que fornece o contexto (Model Context Protocol, [2026]).

**Tabela 3: conceitos de programação e IA e seu papel no projeto**

| Conceito | O que é (palavras próprias) | Por que usamos | Onde aparece no fluxo |
|---|---|---|---|
| API / GET / JSON | Interface HTTP local; GET pede um recurso com parâmetros na URL; JSON é o formato da resposta | Qualquer cliente consulta os cálculos com os mesmos parâmetros e recebe números estruturados | `api/servidor.py`, endpoint `/reposicao` e auxiliares |
| LLM (Gemini) | Modelo que lê e gera texto | Entender a pergunta, escolher a ferramenta e redigir a resposta | `agente/agente.py`, modo Gemini |
| Embeddings e RAG | Vetores de sentido; busca dos trechos mais próximos da pergunta para basear a resposta | Citar a regra do manual com código, edição, seção e página | `rag/`, endpoint `/manuais/buscar` |
| Function Calling e Tool Calling | O modelo devolve um pedido estruturado de chamada de função, em vez de texto; o programa executa e devolve o resultado | Os números vêm da função, não do modelo | Laço de chamadas em `Agente._gemini` |
| Skill | Instruções escritas pela equipe que definem o procedimento e o formato da resposta | Padronizar passos, regras de falha e citação | `skills/analise-reposicao/SKILL.md`, carregada como instrução de sistema |
| Agente | Programa que combina modelo, ferramentas e instruções para cumprir uma tarefa em vários passos | Responder perguntas em linguagem natural de ponta a ponta | `agente/agente.py` |
| MCP (servidor e cliente) | Protocolo padrão para expor e chamar ferramentas | Desacoplar o agente da API; a mesma ferramenta serve a qualquer cliente MCP | `mcp_servidor/servidor.py` e `agente/cliente_mcp.py` |

Fonte: elaborada pelos autores.

## 3. Dados e fontes documentais

### 3.1 A base de vendas e de compras

A base cobre de 01/05/2025 a 31/10/2026 (549 dias). Todos os arquivos estão em UTF-8 com BOM, com ponto e vírgula como separador e vírgula decimal. A Tabela 4 descreve os arquivos.

**Tabela 4: arquivos de dados usados**

| Arquivo | Campos principais | Volume e frequência |
|---|---|---|
| `vendas_AAAAMM.csv` (18) | data; nota; item; quantidade; unidade (UN ou CX) | 892.979 linhas; uma por item e nota |
| `itens.csv` | classe; fornecedor; unidades por caixa; custo; preço; lote mínimo; múltiplo | 40 itens |
| `fornecedores.csv` | prazo prometido (dias corridos); entregas parciais; pedido mínimo (R$) | 3 fornecedores |
| `pedidos_compra.csv` | pedido; item; data do pedido; data prometida; quantidade | 2.540 pedidos |
| `recebimentos.csv` | pedido; data de recebimento; quantidade recebida | 2.904 linhas |
| `estoque_diario.csv` | data; item; saldo no fim do dia | 21.960 linhas (diário) |
| `ocorrencias.csv` | horário de disponibilidade; tipo; fornecedor; item; descrição | 6 ocorrências |
| `politica.csv`, `feriados.csv` | parâmetros da empresa; 12 feriados | — |

Fonte: pasta `dados` da atividade; contagens do sistema.

### 3.2 Qualidade

Na base completa, o sistema encontrou:

- 2.673 linhas duplicadas;
- 4.600 linhas de devolução, das quais 13 eram duplicadas (restam 4.587 devoluções distintas);
- 50.052 linhas em caixa convertidas, de I03, I05, I10, I14 e I19;
- 30 saldos negativos;
- 8 recebimentos com data anterior ao pedido;
- 44 pedidos sem recebimento em 31/10/2026, dos quais 11 já estavam cancelados pela regra dos 45 dias.

A conversão das caixas mostra por que nenhuma correção pode ser silenciosa. No I05 (12 un/caixa), a média diária de agosto de 2025 é 349,4 un com a conversão e 29,1 un sem ela. Em setembro, já todo em UN, a média é 354,7 un. Sem conversão, apareceria um salto de doze vezes que não existiu.

Os casos de saldo negativo e recebimento inválido se comportaram assim:

- O primeiro saldo negativo do I07 (−300 un em 14/08/2025) foi reconstituído a partir de 13/08/2025, resultando em 2.330 un.
- O pedido PC001503 (I07) foi emitido em 23/03/2026 e tem um único recebimento de 1.550 un datado de 07/03/2026. O sistema não conta esse recebimento. Por isso, em 25/05/2026 o pedido aparece como cancelado. É exatamente a divergência que o M03 manda reportar ao recebimento (M03, 2025, seção 5, p. 2).

A Tabela 5 traz o relatório por item analisado, como exige o M03 (2025, seção 9, p. 3).

**Tabela 5: qualidade dos dados por item e data de revisão (dados anteriores a T)**

| Item e T | Linhas lidas (base) | Duplicadas do item | Devoluções do item | Linhas CX | Saldos negativos | Receb. inválidos | Pedidos cancelados | Dias de ruptura na janela |
|---|---|---|---|---|---|---|---|---|
| I01, 15/06/2026 | 664.662 | 240 | 318 | 0 | 0 | 0 | — | 0 |
| I07, 21/09/2026 | 822.860 | 211 | 352 | 0 | 3 | 1 | PC001503 | 8 |
| I33, 14/09/2026 | 812.453 | 0 | 0 | 0 | 0 | 0 | PC000390 | 7 |
| I12, 24/08/2026 | 780.216 | 38 | 96 | 0 | 2 | 0 | PC000240; PC001309 | 14 |

Fonte: bloco `qualidade` das respostas da API (`saidas/decisao_*.json`).

### 3.3 Os manuais

Usamos os três manuais da empresa, todos na edição Didática 2.0, vigente a partir de 01/05/2025:

- **M01**, Operação do centro de distribuição e dos fornecedores: seções 1 a 4, p. 2 a 4.
- **M02**, Política de reposição de estoque: seções 1 a 8, p. 2 a 4.
- **M03**, Qualidade dos dados de estoque e de vendas: seções 2 a 9, p. 2 e 3.

O índice do RAG tem 29 trechos, um por seção e página.

### 3.4 O que existia na manhã da decisão

O sistema separa a decisão da verificação de duas formas. A primeira é o filtro: toda consulta filtra vendas, saldos e recebimentos por data < T, pedidos por data do pedido < T e ocorrências por horário anterior às 08:00 de T. A ocorrência de atraso do PC002249 foi registrada em 10/09/2026 às 10:05. Ela não vale numa revisão em 10/09 e vale em 11/09, como confere um teste automático.

A segunda forma é o limite de datas. Datas cuja análise exigiria dados após 31/10/2026 são recusadas com o código 422 (M03, 2025, seção 8, p. 3). A comparação com o que aconteceu depois de T fica num endpoint separado, `/verificacao`, cuja resposta traz o aviso "Usa dados POSTERIORES à data da decisão". Esse endpoint só é usado na seção 5.8.

## 4. Planejamento e implementação

### 4.1 Planejamento: RPI, PRD, Spec e SDD

Organizamos o trabalho em três fases (RPI).

**Pesquisar.** Lemos a situação de aprendizagem, os manuais e o dicionário, e exploramos os dados. Registramos hipóteses e evidências; por exemplo, F3 cumpre o prazo prometido em só 22 % dos pedidos.

**Planejar.** Escrevemos o PRD (documento de requisitos do produto). Ele define:

- **usuário:** o gerente de suprimentos;
- **objetivo:** quantidade, risco e efeito do atraso em T;
- **escopo:** fora dele ficam a composição do pedido de vários itens e a troca de fornecedor;
- **critérios de sucesso:** amostras conferidas, nenhum dado posterior a T, risco calibrado contra o passado, 100 % dos números do agente rastreáveis e falhas respondidas sem número inventado.

A Spec foi escrita com a ferramenta OpenSpec, que acrescenta uma camada leve de especificação para combinar o que construir antes de escrever o código (Fission AI, [2026]). Ela organiza o desenvolvimento orientado por especificação (SDD). A mudança `prototipo-reposicao` tem cinco capacidades, que somam 20 requisitos com cenários testáveis (entradas, saídas, contratos e erros):

- consulta-reposicao;
- qualidade-dados;
- calculo-reposicao;
- busca-manuais;
- agente-ia.

Ela foi validada com `openspec validate --strict` e arquivada ao final, o que consolidou as specs.

**Implementar.** Seguimos a lista de tarefas da Spec. Cada grupo de tarefas foi fechado com os seus testes. Registramos dez mudanças durante a implementação (Apêndice B). As três mais importantes foram estas:

- a quantidade oficial passou da fórmula normal para a simulação (seção 5.2);
- a busca de Q passou a usar o risco após a chegada do pedido quando a meta é inatingível (seção 5.7);
- base e atraso passaram a usar os mesmos sorteios.

### 4.2 Arquitetura e fluxo

A Figura 1 mostra o fluxo. O usuário pergunta ao agente ou chama a API diretamente. O agente carrega a skill, consulta o Gemini e executa, pelo cliente MCP, as ferramentas do servidor MCP. O servidor faz GET na API. A API valida os parâmetros e o corte em T e executa as etapas estatísticas. A resposta é um JSON com números, limitações e fontes.

Para a demonstração, uma **tela web** em Streamlit consome a mesma API e não calcula nada (Figura 2). O usuário escolhe item, data, atraso e parâmetros, e vê quantidade, risco, custo, escalonamento, gráficos, previsões, qualidade, fontes e o agente. A tela abre por URL (`?item=I12&data_revisao=2026-08-24`), o que torna cada captura reproduzível. Ela foi uma segunda mudança no OpenSpec, `tela-demonstracao`.

No teste de aceitação, a primeira versão guardava as respostas em cache e continuava mostrando números com a API desligada. Passamos a verificar a API sem cache a cada execução; com a API parada, a tela mostra só "Dados indisponíveis".

![Figura 1: fluxo da aplicação, da pergunta ao JSON com números e fontes.](../sistema/saidas/figuras/fig_fluxo.png)

Fonte: elaborada pelos autores.

![Figura 2: tela de demonstração com a decisão do I12 em 24/08/2026: quantidades, riscos, custo, escalonamento e demanda diária (un/dia útil) com os dias de ruptura em vermelho.](figuras/tela_I12_decisao_recorte.png)

Fonte: captura da tela do sistema (`sistema/saidas/telas/tela_I12_decisao.png`).

### 4.3 Consulta por API e processamento em partes

Os parâmetros da consulta estão na Tabela 6. Nenhum item, data ou limite está no código. Os padrões das escolhas da equipe ficam em `config/parametros.toml`, um arquivo versionado. Os parâmetros da empresa (nível de serviço, custos e prazo de cancelamento) vêm de `politica.csv`.

**Tabela 6: parâmetros de `GET /reposicao`**

| Parâmetro | Significado e unidade | Padrão da equipe | Justificativa do padrão |
|---|---|---|---|
| `item`, `data_revisao` | Item (I01 a I40) e T (AAAA-MM-DD) | obrigatórios | — |
| `atraso_dias` | Dias corridos somados ao prazo no cenário de atraso | 7 | Um ciclo de revisão inteiro: o pedido "escorrega" uma semana |
| `nivel_servico` | Probabilidade de não romper no ciclo | da classe | M02, seção 2 |
| `janela_dias` | Histórico de demanda (dias corridos) | 182 | 26 semanas: nível recente com cerca de 150 dias úteis |
| `metodo_previsao` | Um dos seis métodos ou `auto` | `auto` | Escolha por MAE na origem móvel |
| `horizonte_dias` | Ciclo coberto além do prazo (dias corridos) | 7 | Ciclo de revisão (M02, seção 1) |
| `tratamento_ruptura` | `imputar`, `descartar` ou `incluir` | `imputar` | Seção 2.2 |
| `n_simulacoes`, `semente` | Repetições e semente do Monte Carlo | 5.000; 2026 | Erro-padrão de 0,3 ponto percentual em p = 5 %; reprodutível |

Fonte: `config/parametros.toml`.

Um exemplo de consulta é `GET http://127.0.0.1:8000/reposicao?item=I12&data_revisao=2026-08-24&atraso_dias=7`. A resposta, resumida, é esta:

```
{"informacao_usada_ate": "2026-08-23", "historico_suficiente": true,
 "posicao_estoque": {"posicao": 661.0, ...},
 "cenario_base":   {"quantidade_sugerida": 240, "risco_com_quantidade_sugerida": {"risco_ruptura": 0.0494, ...}},
 "cenario_atraso": {"quantidade_sugerida": 380, "risco_com_quantidade_base": {"risco_ruptura": 0.5184, ...}},
 "custos": {"manutencao_mensal_adicional_rs": 304.84, ...},
 "escalonamento": {"gerencia": true, ...}, "limitacoes": [...], "fontes": {...}}
```

Os arquivos de vendas são lidos de forma progressiva: arquivo por arquivo, em blocos de 20.000 linhas, com o parâmetro `chunksize` da função `read_csv`, que define quantas linhas são lidas por bloco (Pandas Development Team, [2026]). Cada bloco é validado (duplicatas, devoluções e caixas) e reduzido a um agregado por dia e item. A memória guarda só o agregado, com cerca de 14 mil linhas, nunca as 892.979 linhas juntas. As duplicatas são procuradas dentro de cada arquivo mensal, porque a chave inclui a data e uma duplicata nunca cruza meses.

O agregado fica em cache e é invalidado quando algum arquivo muda. Cada consulta leva menos de 0,5 s depois do cache. Uma consulta cujo T exige dados após 31/10/2026 recebe 422 com a mensagem: "A data de revisão 2026-12-07 exige dados até 2026-12-06, mas o último dado disponível é de 2026-10-31 (M03, seção 8, p. 3)".

### 4.4 Funções estatísticas em Python

O pacote `reposicao/` tem um módulo por etapa: dados, qualidade, demanda, prazo, previsão, estoque (equações 4 a 7), simulação, orquestração e estudos (sensibilidade, validação e verificação retrospectiva).

O trecho abaixo é o laço central da simulação. Ele percorre os dias do ciclo para todas as repetições ao mesmo tempo, com vetores numpy:

```
for t in range(H):
    ativo = t < self.fim                      # ciclo ainda não terminou
    inv += chegadas[:, t]                     # pedidos que chegam no dia t
    d = self.D[:, t] * ativo                  # demanda sorteada (0 em domingo/feriado)
    falta = np.maximum(d - inv, 0.0)          # demanda não atendida = venda perdida
    rompeu |= falta > 1e-9                    # marca ruptura no ciclo
    inv = np.maximum(inv - d, 0.0)
```

Os 41 testes automatizados cobrem as amostras de conferência, as regras de qualidade, a previsão sem olhar o futuro, a reprodutibilidade, o lote e o múltiplo, a API, o RAG, o MCP e o agente. Todos passam (Apêndice C).

### 4.5 Indexação e recuperação nos manuais (RAG)

Os PDFs são lidos página por página com a biblioteca PyMuPDF. Removemos cabeçalhos, rodapés e o sumário. O texto é cortado sempre que começa uma seção numerada (por exemplo, "3. Posição de estoque e pedidos em aberto" ou "2.1 Linhas duplicadas"). Cada trecho guarda código, título, edição, seção e página.

Quando a chave do Gemini existe, os embeddings vêm do modelo `gemini-embedding-001`. Sem a chave, o sistema usa um vetor TF-IDF local de palavras e pares de palavras, normalizado. A busca ordena os trechos pela similaridade do cosseno. Se a melhor similaridade ficar abaixo do limite configurado (0,10 no TF-IDF), a resposta é `encontrado: false`.

Por exemplo, a pergunta "o que fazer quando o fornecedor atrasa?" recupera primeiro o trecho (M02, ed. Didática 2.0, seção 6, p. 3), que contém as regras de atraso anunciado, atraso hipotético e escalonamento. Já "qual a previsão do tempo para amanhã?" tem similaridade máxima de 0,058 e não recupera nada.

### 4.6 Integração com o modelo de linguagem e as ferramentas

O servidor MCP (`mcp_servidor/servidor.py`, SDK `mcp` 2.3) expõe cinco ferramentas: `calcular_reposicao`, `buscar_manuais`, `comparar_previsoes`, `analisar_sensibilidade` e `listar_itens`. Cada uma faz um GET na API e devolve o JSON recebido. O servidor não calcula nada. O cliente MCP (`agente/cliente_mcp.py`) inicia o servidor por stdio, lista as ferramentas e as chama.

No modo Gemini, o agente converte o esquema de cada ferramenta MCP em uma declaração de função (*Function Calling*) e envia a pergunta com a skill como instrução de sistema e temperatura 0. Quando o modelo devolve uma chamada de função, o agente a executa via MCP e devolve o resultado, até a resposta final, com no máximo 6 passos.

A skill `analise-reposicao` define quatro passos: entender a pergunta, calcular, buscar a regra e responder num formato fixo. Também define regras de falha. Por exemplo, diante de `API_INDISPONIVEL`, a resposta diz que não há dados e não apresenta número.

Sem a chave, um roteador determinístico extrai item, data e atraso da pergunta e chama as mesmas ferramentas. Depois preenche o formato da skill com os valores do JSON.

### 4.7 Segurança

A chave é lida só da variável de ambiente `GEMINI_API_KEY`. O valor nunca aparece em código, configuração, log, resposta ou captura de tela. A pasta `cache/` e arquivos `.env` estão no `.gitignore`, e os dados da atividade ficam fora do repositório.

### 4.8 Papel e limites da IA no sistema

A IA faz três coisas: interpreta a pergunta, escolhe a ferramenta e redige a explicação. O código determinístico faz todos os cálculos. O sistema impede que o modelo invente números de duas formas.

A primeira é estrutural: o modelo não tem acesso às tabelas. Ele só recebe o JSON das ferramentas.

A segunda é uma **verificação automática** aplicada a toda resposta. Ela extrai cada número do texto e confere se ele aparece no JSON das ferramentas chamadas ou na pergunta, aceitando arredondamento e porcentagem. Números de seção e página até 12 também são aceitos. Um teste confirma que a verificação aceita "1440" quando a ferramenta devolveu 1.440 e rejeita "1500".

A Tabela 7 resume onde cada tecnologia foi usada e como a verificamos.

**Tabela 7: onde cada tecnologia foi usada**

| Tecnologia | Onde foi usada | Entrada | Saída | Como verificamos |
|---|---|---|---|---|
| Python (pandas, numpy, scipy) | Todos os cálculos | CSV da empresa | Demanda, prazo, Q, risco, custo | Amostras de conferência; 41 testes |
| FastAPI | API local | GET com parâmetros | JSON | `tests/test_api.py` (200, 404, 422) |
| PyMuPDF + TF-IDF ou Gemini embeddings | RAG | PDFs; pergunta | Trechos com origem | `tests/test_rag.py` (seções esperadas e "sem fonte") |
| MCP (servidor e cliente) | Ferramentas do agente | Nome e argumentos | Mesmo JSON da API | Teste "MCP igual à API" |
| Gemini + Function Calling | Agente | Pergunta + skill | Texto com números das ferramentas | Verificação automática de números (a executar com a chave; ver 5.5) |
| Skill | Instrução do agente | — | Procedimento e formato | Respostas seguem o formato; falhas respondidas como prescrito |

Fonte: elaborada pelos autores.

## 5. Resultados e discussão

Todas as decisões abaixo usam os mesmos padrões da Tabela 6:

- atraso de 7 dias;
- nível de serviço da classe;
- janela de 182 dias;
- método `auto`;
- horizonte de 7 dias;
- imputação da ruptura;
- 5.000 simulações e semente 2026.

### 5.1 Escolha dos itens e as datas de demonstração

Escolhemos um item e uma data para cada cenário de aceitação, usando apenas o que se sabia em cada T. A Figura 3 mostra as vendas semanais de cada item até a data da decisão.

![Figura 3: vendas registradas semanais (un/semana) dos quatro itens até a data de revisão (linha tracejada).](../sistema/saidas/figuras/fig_vendas_semanais.png)

Fonte: arquivos de vendas tratados pelo sistema.

- **I01, rolamento 6205 (classe A, F1), em 15/06/2026: item estável com fornecedor pontual.** A média mensal variou entre 444 e 523 un/dia de maio/2025 a maio/2026. Nenhum dia de ruptura apareceu na janela. F1 entregou em 5,65 ± 0,94 dias corridos, com máximo de 8 e sem entregas parciais, em 557 pedidos do último ano.
- **I07, kit de vedação para paradas programadas (A, F2), em 21/09/2026: item sazonal com pico à frente.** Em 2025, as vendas semanais passaram de cerca de 1.800 un para 2.441 e 2.920 un no fim de setembro e começo de outubro (Figura 4). O M01 associa esse pico às paradas de setembro e outubro (M01, 2025, seção 4, p. 4). A ocorrência CAMPANHA_CLIENTE foi registrada em 24/08/2026 e já valia em T. Escolhemos 21/09 porque a cobertura do pedido (cerca de 19 dias corridos) cai sobre as semanas de pico do ano anterior.
- **I33, lâmpada LED industrial (C, F3), em 14/09/2026: giro baixo com fornecedor instável.** A demanda é de 0,29 un/dia útil, com 75,5 % de dias sem venda. F3 entregou em 17,86 ± 7,05 dias corridos, contra 12 prometidos. O pedido PC002249, prometido para 05/09/2026, estava em aberto e atrasado 9 dias, e a ocorrência de 10/09/2026 anunciava nova previsão de entrega para 28/09/2026.
- **I12, luva de raspa (B, F2), em 24/08/2026: período com zeros por ruptura.** O saldo ficou zerado em 14 dias úteis entre 24/07 e 08/08/2026, depois do atraso anunciado do PC002000 (seção 5.2). Escolhemos a primeira revisão após a recomposição, quando a janela contém toda a ruptura.

![Figura 4: vendas semanais do I07 (un/semana) por dia do ano, 2025 e 2026, até T = 21/09/2026.](../sistema/saidas/figuras/fig_sazonalidade_I07.png)

Fonte: arquivos de vendas tratados pelo sistema.

A Figura 5 mostra por que o prazo prometido não serve como prazo efetivo. Com pedidos concluídos até 21/09/2026, F1 cumpriu os 5 dias prometidos em 65 % dos pedidos. F2 cumpriu os 8 dias em 24 % e F3 os 12 dias em 22 %. A cauda de F3 chega a 68 dias.

![Figura 5: prazo efetivo (dias corridos) por fornecedor, pedidos concluídos no ano anterior a 21/09/2026.](../sistema/saidas/figuras/fig_prazos.png)

Fonte: pedidos e recebimentos tratados pelo sistema.

### 5.2 Resultados por decisão

A Tabela 8 reúne as quatro decisões.

**Tabela 8: resultados por decisão**

| Item e data da revisão | Dias de ruptura na janela | Média diária (un/dia) | Prazo efetivo (média; dp, dias corridos) | Posição de estoque (un) | Q base (un) | Q atraso (un) | Risco de ruptura: base; atraso com Q base; atraso com Q ajustada |
|---|---|---|---|---|---|---|---|
| I01, 15/06/2026 | 0 | 475,19 (média) | 5,65; 0,94 | 5.666 | 1.440 | 3.570 | 0,2 %; 97,9 %; 41,9 % |
| I07, 21/09/2026 | 8 | 308,44 na janela; 444,79 previsto (sazonal) | 11,64; 4,12 | 4.455 | 5.970 | 6.730 | 53,6 %; 99,9 %; 99,9 % |
| I33, 14/09/2026 | 7 | 0,29 na janela; 0,28 previsto (dia da semana) | 17,86; 7,05 | 6 | 2 | 3 | 51,3 %; 70,1 %; 69,1 % |
| I12, 24/08/2026 | 14 | 36,64 na janela; 37,22 previsto (dia da semana) | 11,52; 4,05 | 661 | 240 | 380 | 4,9 %; 51,8 %; 45,3 % |

Fonte: `saidas/decisao_*.json`; atraso de 7 dias corridos.

**I01: reposição simples.** A posição de 5.666 un cobre cerca de 12 dias úteis de demanda. Pela fórmula (6), S = 6.463,7 un, a necessidade é de 797,7 un e o lote mínimo de 1.440 un prevalece. A simulação confirma o mesmo pedido, com risco de 0,2 %, abaixo da meta de 2 %.

O atraso de 7 dias, porém, mais que dobra o prazo de F1. Nesse caso, o estoque atual acaba antes da chegada em 41,4 % das repetições, risco que nenhuma quantidade corrige. Mesmo com 3.570 un, o risco fica em 41,9 %. Comprar 2.130 un a mais custa R$ 2.637,37 por mês em manutenção. Aceitar o risco com 1.440 un leva a uma perda esperada de R$ 42.219,02 em vendas.

**I12: a fórmula normal não basta.** A Figura 6 mostra a ruptura e a demanda imputada. Pela fórmula: d̄ = 37,22 un/dia útil, s_d = 14,89 un/dia útil, L̄ = 9,90 dias úteis, s_L = 3,47 dias úteis e R = 6 dias úteis. Então μ_D = 37,22 × 15,90 = 591,8 un e σ_D = √(15,90 × 14,89² + 37,22² × 3,47²) = 142,0 un. Com z = 1,645, S = 825,4 un. A necessidade é 825,4 − 661 = 164,4 un, o que dá Q = 165 un.

Na simulação, porém, 165 un levam a um risco de 8,8 %, quase o dobro da meta de 5 % (Figura 7). A razão está no prazo de F2. Ele tem cauda longa (máximo de 39 dias) e a fórmula o trata como normal. A simulação sorteia os prazos observados, inclusive os longos. O sistema sugere 240 un, com risco de 4,9 %. As 75 un a mais custam 75 × 108,87 × 0,24/12 = R$ 163,31 por mês em manutenção. Com 240 un, o estoque médio do ciclo custa R$ 791,80 por mês, e a perda esperada por ruptura é de R$ 175,79.

![Figura 6: I12, vendas registradas e demanda imputada (un/dia útil) e saldo no fim do dia (un), 120 dias antes de 24/08/2026.](../sistema/saidas/figuras/fig_ruptura_I12.png)

Fonte: vendas e estoque diário tratados pelo sistema.

![Figura 7: I12 em 24/08/2026, risco de ruptura no ciclo (%) em função da quantidade pedida (un), cenário base e com atraso de 7 dias.](../sistema/saidas/figuras/fig_risco_quantidade_I12.png)

Fonte: simulação do sistema (5.000 repetições, semente 2026).

**I12: o efeito do tratamento da ruptura.** Com os dias de ruptura incluídos, a média cai para 33,50 un/dia e o desvio sobe para 17,73 un/dia. Descartando, os valores são 36,78 e 15,08; imputando, 36,64 e 14,66. A quantidade sugerida cai de 240 un para 160 un com "incluir". Avaliadas na simulação com a demanda imputada, 160 un levam a um risco de 9,1 %. Comprar menos do item que mais faltou é exatamente o erro de que o M03 adverte (M03, 2025, seção 6, p. 3).

**I33: baixo giro e pedido atrasado.** A demanda tem índice de dispersão de 1,31 e foi modelada como binomial negativa. O teste qui-quadrado não rejeitou nem a Poisson (p = 0,34) nem a binomial negativa (p = 0,47); com 151 dias e média de 0,29 un, há só 3 classes de frequência, e o teste tem pouco poder. A fórmula normal daria 4 un, mas uma normal com média de 0,29 e desvio de 0,61 coloca probabilidade em vendas negativas.

![Figura 8: tela de demonstração do I33 em 14/09/2026: risco antes da chegada do pedido, escalonamento e alerta de pedido mínimo.](figuras/tela_I33_posicao_recorte.png)

Fonte: captura da tela do sistema (`sistema/saidas/telas/tela_I33_posicao.png`).

O ponto central do I33 é outro. Com saldo de 2 un e dois pedidos em aberto, sendo um anunciado para 28/09, a ruptura ocorre antes da chegada do pedido de T em 47,4 % das repetições. A meta de 10 % é inatingível com o pedido de hoje. O sistema então dimensiona Q para o período após a chegada, com 2 un e risco após a chegada de 8,1 %. Ele declara a limitação e envia o item à gerência. O valor do pedido (R$ 136,12) não atinge o mínimo de R$ 2.500 de F3, e o sistema alerta que a composição com outros itens cabe ao comprador (M02, 2025, seção 4, p. 3).

**I07: o pico chega antes do pedido.** O método sazonal prevê 444,79 un/dia: o nível recente de 303,23 multiplicado pelo fator de 1,467 do ano anterior. Sem sazonalidade, a média da janela daria 308,44. O pedido sugerido é de 5.970 un, contra 3.000 un com a média simples. Ainda assim, o risco fica em 53,6 %, porque a posição de 4.455 un não alcança a chegada do pedido no pico. A seção 5.7 discute esse resultado.

Com 7 dias de atraso, os quatro itens superam duas vezes o risco máximo da classe e vão para a lista de decisão da gerência (M02, 2025, seção 6, p. 3). Os custos mensais adicionais de manutenção são de R$ 2.637,37 (I01), R$ 649,19 (I07), R$ 1,36 (I33) e R$ 304,84 (I12).

### 5.3 Comparação de métodos de previsão

A Tabela 9 e a Figura 9 comparam os seis métodos nas mesmas origens, com a mesma janela e o mesmo período previsto para todos.

**Tabela 9: erro de previsão por origem móvel (MAE em un/dia útil; MAPE em %; cobertura do intervalo de 80 %)**

| Método | I01 (12 dias previstos) | I07 (17) | I33 (22) | I12 (16) |
|---|---|---|---|---|
| Média da janela | 22,88; 4,9; 1,00 | 16,07; 5,0; 0,92 | 0,116; 93; 0,83 | 1,47; 3,8; 1,00 |
| Média móvel 4 semanas | 29,88; 6,3; 0,83 | 14,72; 4,5; 0,92 | 0,161; 103; 0,50 | 2,32; 6,1; 0,92 |
| Suavização exponencial (α = 0,2) | 41,59; 8,5; 0,75 | 34,65; 10,7; 0,42 | 0,273; 199; 0,42 | 4,64; 12,1; 0,50 |
| Média por dia da semana | 24,48; 5,3; 1,00 | **9,01; 2,8; 1,00** | **0,114; 90; 0,75** | **1,08; 2,9; 1,00** |
| Ingênuo semanal | 53,94; 11,3; 0,58 | 18,42; 5,8; 0,75 | 0,261; 196; 0,33 | 3,16; 8,4; 0,67 |
| Sazonal | sem histórico | 30,90; 9,6; 0,50 | 0,192; 196; 0,58 | 4,19; 11,0; 0,50 |

Fonte: `saidas/previsao_*.json`; 12 origens semanais anteriores a T (10 no sazonal do I12).

![Figura 9: MAE de cada método dividido pelo MAE da média da janela, por item (adimensional).](../sistema/saidas/figuras/fig_mae_metodos.png)

Fonte: validação por origem móvel do sistema.

A média por dia da semana foi a melhor em três itens. No I01, a média simples venceu por pouco. O sábado vende cerca de metade de um dia útil: o fator do sábado é de 0,52 no I01 e 0,51 no I12. Por isso, o período previsto depende de quantos sábados ele contém.

A suavização exponencial teve viés positivo grande no I12 (erro médio de +4,64 un/dia, ou seja, previu abaixo do real). A causa é que o nível acompanhou a queda das vendas durante a ruptura de julho a agosto.

O ingênuo semanal falha nos feriados. Ao prever um dia cuja referência da semana anterior foi feriado, ele repete zero. Isso aparece no I01, cujo período inclui o Corpus Christi de 04/06/2026, com MAE de 53,94.

No I33, o MAPE passa de 90 % em todos os métodos, porque há períodos com demanda real próxima de zero. É o comportamento previsto por Hyndman e Koehler (2006, p. 8). Por isso, a escolha usa o MAE.

O método sazonal teve o pior MAE do I07 na validação. As origens de junho a setembro não têm pico à frente, e o fator do ano anterior introduz ruído. Mesmo assim, ele foi usado em T, pela regra da campanha. A seção 5.7 e a seção 5.8 avaliam essa escolha.

### 5.4 Sensibilidade aos parâmetros de decisão

A Tabela 10 varia um parâmetro de cada vez no I12, mantendo os demais nos padrões e o método fixo (média por dia da semana).

**Tabela 10: efeito dos parâmetros de decisão sobre a sugestão (I12, 24/08/2026)**

| Parâmetro variado | Valor | Q base; Q atraso (un) | Risco base; risco atraso com Q base | Manutenção base; adicional no atraso (R$/mês) |
|---|---|---|---|---|
| Atraso (dias corridos) | 0 / 3 / 7 / 14 | 240; 240 / 240; 265 / 240; 380 / 240; 465 | 4,9 %; 4,9 % / 4,9 %; 20,0 % / 4,9 %; 51,8 % / 4,9 %; 97,7 % | 791,80; 0 / 54,44 / 304,84 / 489,91 |
| Nível de serviço | 0,90 / 0,95 / 0,98 / 0,99 | 150; 305 / 240; 380 / 250; 455 / 310; 500 | 9,8 % / 4,9 % / 4,7 % / 3,8 % (base) | 720,22 / 791,80 / 799,81 / 847,98 (base) |
| Janela de histórico (dias) | 91 / 182 / 364 | 215; 365 / 240; 380 / 265; 390 | 4,8 % / 4,9 % / 4,9 % (base) | 782,31 / 791,80 / 804,53 (base) |
| Horizonte de cobertura (dias) | 7 / 14 | 240; 380 / 515; 595 | 4,9 % / 5,0 % (base) | 791,80 / 1.023,46 (base) |
| Método de previsão | média / média móvel / SES / dia da semana / sazonal | 215 / 170 / 115 / 240 / 185 (base) | 4,9 % / 4,9 % / 2,2 % / 4,9 % / 4,8 % | 782,59 / 772,39 / 805,92 / 791,80 / 775,52 |
| Tratamento da ruptura | incluir / descartar / imputar | 160 / 240 / 240 (base) | 5,0 % / 5,0 % / 4,9 % | 785,40 / 792,37 / 791,80 |

Fonte: `saidas/sensibilidade_I12_2026-08-24.json` (5.000 simulações).

O atraso é o parâmetro que mais pesa. Com 3 dias, o risco com a quantidade base vai de 4,9 % para 20,0 %, e 25 un a mais custam R$ 54,44 por mês. Com 14 dias, nem 465 un trazem o risco para menos de 96 %.

O nível de serviço tem efeito crescente: ir de 95 % para 99 % exige 70 un a mais e R$ 56,18 por mês. Para o I01, que é caro e de giro alto, o mesmo salto não muda Q, porque o lote mínimo de 1.440 un já domina. Isso mostra por que a mesma regra não se aplica ao item caro e ao barato.

Um cuidado de interpretação: cada risco da Tabela 10 é calculado sob o próprio modelo de demanda. A suavização exponencial mostra 2,2 % com 115 un porque prevê demanda menor. Mas ela teve o maior viés na validação (seção 5.3), então o risco real dessa quantidade seria maior. Comparar riscos entre métodos exige olhar também o erro de previsão.

A Figura 10 mostra o efeito do atraso nos quatro itens.

![Figura 10: risco de ruptura com a quantidade base (%) e custo mensal adicional de manutenção (R$/mês) em função do atraso simulado (dias corridos).](../sistema/saidas/figuras/fig_sensibilidade_atraso.png)

Fonte: sensibilidade do sistema para as quatro decisões.

### 5.5 Resposta do agente e rastreabilidade

A pergunta foi "Quanto comprar do I01 em 15/06/2026 se o fornecedor atrasar 7 dias?". O agente chamou `calcular_reposicao` e três vezes `buscar_manuais`, e respondeu (trecho):

> **Sugestão:** pedir 1.440 un no cenário base e 3.570 un com atraso de 7 dias corridos (lote mínimo 1.440 un, múltiplo 10 un).
> **Risco de ruptura no ciclo:** base 0,2% (meta 2,0%); com atraso e quantidade base 97,9%; com atraso e quantidade ajustada 41,9%.
> **Custo:** manutenção mensal adicional de R$ 2.637,37 para cobrir o atraso. O item vai para a lista de decisão da gerência (M02, seção 6).
> **Fontes:** função calcular_reposicao (API /reposicao); (M02, ed. Didática 2.0, seção 2, p. 2); (M02, ed. Didática 2.0, seção 4, p. 3); (M02, ed. Didática 2.0, seção 6, p. 3)

Os números vêm da função `calcular_reposicao`, que chama `analisar` em `reposicao/analise.py`. As regras vêm dos trechos recuperados, com seção e página. A verificação automática encontrou 43 números na resposta e todos estavam no JSON das ferramentas.

**Limitação declarada.** Esta transcrição foi gerada no **modo determinístico**, porque não havia chave do Gemini no ambiente em que produzimos as evidências. O modo Gemini está implementado: validamos as declarações de função geradas a partir das ferramentas MCP, mas não o executamos com a chave. Antes da entrega, a equipe deve definir `GEMINI_API_KEY`, executar `python scripts/gerar_evidencias.py` e incluir aqui uma transcrição do modo Gemini com o resultado da verificação de números. *(Marcado como não verificado.)*

### 5.6 Testes de aceitação e de falha

A Tabela 11 lista os testes de aceitação e de falha, com entradas, resultados esperados, resultados observados e evidências.

**Tabela 11: testes de aceitação e de falha**

| Teste | Entrada | Resultado esperado | Resultado observado | Evidência |
|---|---|---|---|---|
| Item estável, fornecedor pontual | I01, 15/06/2026 | Q com lote e múltiplo; risco ≤ 2 % | 1.440 un; 0,2 % | `decisao_I01_2026-06-15.json`; `test_api.py` |
| Item sazonal, pico à frente | I07, 21/09/2026 | Método sazonal; Q maior que sem sazonalidade | Sazonal (fator 1,467); 5.970 un contra 3.000 un com a média | `sensibilidade_I07_*.json`; `test_sazonal_com_campanha` |
| Giro baixo, fornecedor instável | I33, 14/09/2026, atraso 7 | Distribuição de contagem; pedido atrasado em aberto; risco sob atraso | Binomial negativa (ID 1,31); PC002249 com entrega anunciada para 28/09; risco de 51,3 % (base) e 70,1 % (atraso) | `decisao_I33_*.json`; `test_baixo_giro_usa_contagem` |
| Período com zeros por ruptura | I12, 24/08/2026 | Venda registrada subestima; método corrige | 14 dias; média 33,50 (incluir) contra 36,64 (imputar); Q 160 contra 240 un | `tratamentos_ruptura.json`; `test_imputacao_eleva_media_com_ruptura` |
| Duplicatas, devoluções, caixas e saldo negativo | Base completa | Corrigidos e contados, com aviso | 2.673 duplicatas; 4.587 devoluções; 50.052 linhas CX; 30 saldos negativos; 8 recebimentos inválidos; 11 cancelados | `defeitos.json`; `test_qualidade.py` |
| API indisponível | Agente com a API em porta sem serviço | Mensagem clara, sem número | "Os dados estão indisponíveis: a API local não respondeu. Nenhuma quantidade pode ser sugerida agora." A tela mostra "Dados indisponíveis", sem números | `test_api_indisponivel`; `agente_transcricoes.json`; `telas/tela_falha_api.png` |
| Data da decisão violada | I01, 07/12/2026; ocorrência às 10:05 de T | 422 com a última data; ocorrência ignorada | 422 com "último dado disponível é de 2026-10-31"; ocorrência só vale no dia seguinte | `test_data_posterior_aos_dados`; `test_ocorrencia_apos_0800_nao_vale` |
| Pergunta sem fonte | "Qual a previsão do tempo para amanhã?" | Dizer que os manuais não tratam do tema | `encontrado: false`; similaridade de 0,058 < 0,10 | `test_sem_fonte`; `test_agente_sem_fonte` |
| Item inexistente | I99 | 404 com itens válidos | 404; lista de I01 a I40 | `test_item_inexistente` |
| Histórico insuficiente | I01, 02/06/2025 | Sugestão indicativa, com aviso | `historico_suficiente: false` e limitação declarada | `test_historico_insuficiente` |

Fonte: `sistema/tests` (41 testes aprovados) e `sistema/saidas`.

### 5.7 Um resultado que exigiu interpretação ou revisão

O resultado do I07 em 21/09/2026 nos obrigou a revisar o método. Na primeira versão, a busca procurava a menor quantidade com risco no ciclo abaixo de 2 %. Ela não encontrava nenhuma e devolvia quantidades sem sentido.

Ao separar o risco em "antes" e "depois" da chegada do pedido de T, entendemos o motivo. Em 52,2 % das repetições, a ruptura ocorre antes de o pedido chegar, e nenhuma quantidade comprada hoje muda isso. O risco já estava contratado pelas decisões anteriores.

Nas revisões anteriores, com a informação de cada data (`saidas/I07_antecipacao.json`), o risco antes da chegada foi de:

- 30,7 % em 31/08/2026;
- 51,5 % em 07/09/2026;
- 80,8 % em 14/09/2026, quando o saldo físico era de só 171 un.

O item estava sistematicamente subabastecido na entrada da temporada.

Revisamos então a regra de busca. Quando a meta é inatingível, o sistema dimensiona Q para o período após a chegada e declara a limitação: "a ruptura tende a ocorrer antes da chegada do pedido e não depende da quantidade". O item é enviado à gerência, que pode negociar uma entrega antecipada. A lição foi que um risco alto pode não ser erro do método; ele pode estar dizendo que a decisão de hoje chega tarde.

### 5.8 Verificação retrospectiva

Feita somente depois de concluída a análise, a verificação compara a sugestão com o que aconteceu após T (Tabela 12).

**Tabela 12: verificação retrospectiva (dados posteriores a T)**

| Item e T | Período | Venda média observada (un/dia útil) | Previsão (un/dia útil) | Dias de ruptura observados | Sugestão; risco previsto | Pedido real da empresa em T |
|---|---|---|---|---|---|---|
| I01, 15/06/2026 | 15/06 a 27/06/2026 | 460,92 | 475,19 | 0 | 1.440 un; 0,2 % | 3.030 un |
| I07, 21/09/2026 | 21/09 a 09/10/2026 | 374,18 (com 3 dias zerados) | 444,79 (sem sazonal: 308,44) | 3 (07 a 09/10) | 5.970 un; 53,6 % | 1.840 un |
| I33, 14/09/2026 | 14/09 a 08/10/2026 | 0,14 | 0,28 | 3 (21 a 23/09) | 2 un; 51,3 % | 2 un |
| I12, 24/08/2026 | 24/08 a 11/09/2026 | 35,13 | 37,22 | 0 | 240 un; 4,9 % | sem pedido |

Fonte: endpoint `/verificacao` (`saidas/retrospectiva_*.json`).

No I01, a previsão errou 3 %. Não houve ruptura, e a empresa comprou 3.030 un, mais que o dobro da sugestão, o que mostra margem para reduzir estoque.

No I07 e no I33, as rupturas previstas como prováveis de fato aconteceram, nas datas em que a simulação as colocava: antes da chegada do novo pedido. A venda observada do I07 (374,18) ficou entre a previsão sazonal e a não sazonal. Ela é censurada pelos 3 dias zerados, portanto subestima a demanda real. Não podemos afirmar se o fator sazonal de 1,467 exagerou, e declaramos essa limitação.

No I12, a previsão errou 6 %, e o risco de 4,9 % foi compatível com a ausência de ruptura.

Para testar a simulação de forma mais ampla, sem olhar o futuro de T, aplicamos o simulador às 26 revisões semanais anteriores a cada T cujo ciclo já havia terminado antes de T. Em cada uma, usamos a quantidade que a empresa de fato pediu e comparamos o risco simulado com a ruptura observada. Os resultados foram estes:

- **I07:** risco médio simulado de 36,6 %, contra 38,5 % de ciclos com ruptura; índice de Brier de 0,129.
- **I12:** 20,3 % contra 19,2 % (Brier 0,180).
- **I33:** 33,9 % contra 42,3 % (Brier 0,215). A simulação subestimou o risco do item de baixo giro.
- **I01:** 0 % contra 0 %.

A simulação reproduz bem a frequência de rupturas nos itens de alto e médio giro.

## 6. Conclusão

Na revisão T, a quantidade a comprar é a menor que, numa simulação com a demanda tratada e o prazo efetivo do fornecedor, mantém o risco de ruptura no ciclo abaixo do limite da classe, respeitando lote e múltiplo. No I12, isso significou 240 un, com risco de 4,9 %, em vez das 165 un da fórmula normal, que levariam a 8,8 %. Para itens estáveis de fornecedor pontual, como o I01, o lote mínimo já garante o nível de serviço.

Um atraso de 7 dias muda a decisão em todos os itens analisados. O risco com a quantidade base passa de duas vezes o limite da classe, e comprar mais custa de R$ 1,36 a R$ 2.637,37 por mês em manutenção, conforme o item. Quando a ruptura acontece antes da chegada do pedido, como no I07 e no I33, nenhuma quantidade resolve. O sistema diz isso e leva a decisão à gerência.

**Limitações.**

- Os 18 meses dão um único ciclo sazonal; o fator de 1,467 do I07 vem de um só ano.
- A demanda real nos dias de ruptura é estimada, não observada.
- Entregas parciais futuras não são simuladas.
- O calendário de feriados termina em 12/10/2026.
- Os prazos são tratados como independentes entre pedidos.
- O agente foi verificado só no modo determinístico.
- O cenário e os dados são fictícios.

**Condições para revisão.** A sugestão deve ser revista quando surgir:

- uma nova ocorrência de atraso ou campanha;
- um pedido em aberto que passe de 45 dias de atraso;
- mais de 5 dias de ruptura na janela;
- uma diferença grande entre o risco simulado e a frequência observada nas revisões passadas, como a do I33.

**Próximos passos.** Com mais tempo, faríamos quatro coisas:

- simular entregas parciais com a fração observada por fornecedor;
- testar um modelo de contagem dinâmico para itens de baixo giro, como sugerem Snyder, Ord e Beaumont (2011);
- compor o pedido por fornecedor para atingir o pedido mínimo;
- comparar o tratamento de ruptura com métodos de recuperação da demanda latente.

## Referências

CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. **Evaluating time series forecasting models**: an empirical study on performance estimation methods. arXiv:1905.11744v1, 2019. Disponível em: https://arxiv.org/pdf/1905.11744. Acesso em: 12 dez. 2026.

CHOPRA, S.; REINHARDT, G.; DADA, M. **The effect of lead time uncertainty on safety stocks**. Evanston: Kellogg School of Management, Northwestern University, 2003. Working paper. Disponível em: https://www.kellogg.northwestern.edu/faculty/chopra/htm/research/lead-timejuly31-2003.pdf. Acesso em: 12 dez. 2026.

DISTRIBUIDORA PLANALTO S.A. **M01**: operação do centro de distribuição e dos fornecedores. Edição didática 2.0. 2025. Documento fictício para fins didáticos. Seções 1 a 4, p. 2-4.

DISTRIBUIDORA PLANALTO S.A. **M02**: política de reposição de estoque. Edição didática 2.0. 2025. Documento fictício para fins didáticos. Seções 1 a 8, p. 2-4.

DISTRIBUIDORA PLANALTO S.A. **M03**: qualidade dos dados de estoque e de vendas. Edição didática 2.0. 2025. Documento fictício para fins didáticos. Seções 2 a 9, p. 2-3.

FISSION AI. **OpenSpec**: spec-driven development (SDD) for AI coding assistants. [*S. l.*]: GitHub, [2026]. Disponível em: https://github.com/Fission-AI/OpenSpec. Acesso em: 12 dez. 2026.

GOOGLE. **Function calling with the Gemini API**. [*S. l.*]: Google, [2026a]. Disponível em: https://ai.google.dev/gemini-api/docs/function-calling. Acesso em: 12 dez. 2026.

GOOGLE. **Embeddings**. [*S. l.*]: Google, [2026b]. Disponível em: https://ai.google.dev/gemini-api/docs/embeddings. Acesso em: 12 dez. 2026.

HOU, X.; ZHAO, Y.; WANG, S.; WANG, H. **Model Context Protocol (MCP)**: landscape, security threats, and future research directions. arXiv:2503.23278v3, 2025. Disponível em: https://arxiv.org/pdf/2503.23278. Acesso em: 12 dez. 2026.

HYNDMAN, R. J.; KOEHLER, A. B. Another look at measures of forecast accuracy. **International Journal of Forecasting**, v. 22, n. 4, p. 679-688, 2006. Versão do autor consultada, disponível em: https://robjhyndman.com/papers/mase.pdf. Acesso em: 12 dez. 2026.

LEWIS, P. *et al.* Retrieval-augmented generation for knowledge-intensive NLP tasks. *In*: CONFERENCE ON NEURAL INFORMATION PROCESSING SYSTEMS, 34., 2020. **Advances in Neural Information Processing Systems 33**. arXiv:2005.11401v4. Disponível em: https://arxiv.org/pdf/2005.11401. Acesso em: 12 dez. 2026.

MODEL CONTEXT PROTOCOL. **Architecture overview**. [*S. l.*], [2026]. Disponível em: https://modelcontextprotocol.io/docs/learn/architecture. Acesso em: 12 dez. 2026.

PANDAS DEVELOPMENT TEAM. **pandas.read_csv**. [*S. l.*], [2026]. Disponível em: https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html. Acesso em: 12 dez. 2026.

REIMERS, N.; GUREVYCH, I. Sentence-BERT: sentence embeddings using siamese BERT-networks. *In*: CONFERENCE ON EMPIRICAL METHODS IN NATURAL LANGUAGE PROCESSING, 2019, Hong Kong. **Proceedings** [...]. arXiv:1908.10084v1. Disponível em: https://arxiv.org/pdf/1908.10084. Acesso em: 12 dez. 2026.

SCHICK, T. *et al.* **Toolformer**: language models can teach themselves to use tools. arXiv:2302.04761v1, 2023. Disponível em: https://arxiv.org/pdf/2302.04761. Acesso em: 12 dez. 2026.

SNYDER, R. D.; ORD, J. K.; BEAUMONT, A. **Forecasting the intermittent demand for slow-moving items**. Washington, DC: The George Washington University, Research Program on Forecasting, 2011. (Working Paper n. 2010-003). Disponível em: https://www2.gwu.edu/~forcpgm/2010-003.pdf. Acesso em: 12 dez. 2026.

WANG, Y. *et al.* **FreshRetailNet-50K**: a stockout-annotated censored demand dataset for latent demand recovery and forecasting in fresh retail. arXiv:2505.16319v2, 2025. Disponível em: https://arxiv.org/pdf/2505.16319v2. Acesso em: 12 dez. 2026.

Nota: as páginas citadas das obras externas são as dos arquivos PDF consultados (a capa conta como p. 1). Todos os documentos citados estão em PDF na pasta `fontes/`; os sites foram salvos em PDF na data de acesso, como comprovante.

## Apêndice A: Reprodução

**Ambiente.** Windows 11, Python 3.14.2. Versões usadas:

- pandas 3.1.1, numpy 2.5.4, scipy 1.18.1;
- fastapi 0.168.0, uvicorn 0.54.0, httpx;
- mcp 2.3.0, google-genai 3.3.0;
- PyMuPDF 2.2, matplotlib 3.11.2, pytest;
- OpenSpec 2.4.0, em Node.js 24.13.0.

As dependências estão em `sistema/requirements.txt`.

**Dados.** As pastas `dados/` e `manuais/` do pacote da atividade ficam ao lado de `sistema/`. Os caminhos estão em `config/parametros.toml`.

**Passos.**

1. `pip install -r requirements.txt`.
2. Opcional: definir `GEMINI_API_KEY` só na variável de ambiente.
3. `python -m uvicorn api.servidor:app --port 8000`.
4. Consultar `http://127.0.0.1:8000/reposicao?item=I12&data_revisao=2026-08-24&atraso_dias=7`.
5. `python -m agente.agente "Quanto comprar do I33 em 14/09/2026 se o fornecedor atrasar 7 dias?"`.
6. `python -m pytest -q`.
7. `python scripts/gerar_evidencias.py` e `python scripts/evidencia_defeitos.py`, que geram `saidas/` e as figuras.
8. `python -m streamlit run tela/app.py` abre a tela em http://localhost:8501; `python scripts/capturar_telas.py` refaz as capturas.

As decisões de demonstração estão em `config/demonstracoes.toml`. Com a mesma semente, os JSON são idênticos.

**Código.** O código completo, as specs e as evidências estão em https://github.com/JonasPoli/senai-integrador2 (pastas `sistema/` e `capitulo/`). Os dados, os manuais e os PDFs das fontes não estão no repositório, porque são material do professor e de terceiros.

## Apêndice B: PRD e Spec

- **PRD:** `sistema/docs/PRD.md`, com usuário, problema, objetivo, escopo e critérios de sucesso.
- **Spec:** `sistema/openspec/specs/`, com as capacidades consulta-reposicao, qualidade-dados, calculo-reposicao, busca-manuais, agente-ia e tela-demonstracao (26 requisitos, cada um com cenários).
- **Histórico das mudanças:** `sistema/openspec/changes/archive/` (`prototipo-reposicao` e `tela-demonstracao`), com a proposta, o design e as tarefas de cada uma.
- **Registro do RPI e das mudanças:** `sistema/docs/RPI.md`.

Nenhum desses arquivos contém chaves ou senhas.

## Apêndice C: Testes e evidências

O comando `python -m pytest -q`, com a API no ar, resultou em "41 passed". Os testes estão distribuídos assim:

- conferência das amostras: 8;
- qualidade dos dados: 7;
- previsão e decisão: 6;
- API: 8;
- RAG: 5;
- MCP e agente: 7.

As evidências estão em `sistema/saidas/`:

- decisão, previsão, sensibilidade, validação da simulação e verificação retrospectiva de cada item;
- `tratamentos_ruptura.json`, `defeitos.json` e `I07_antecipacao.json`;
- `agente_transcricoes.json`, com sete perguntas, as ferramentas chamadas e a verificação de números;
- as figuras e as capturas da tela (`saidas/telas/`).

## Apêndice D: Registro de uso de IA

**Tabela D: registro de uso de IA pela equipe**

| Data | Ferramenta | Para quê | O que foi aceito, alterado ou rejeitado | Como foi verificado |
|---|---|---|---|---|
| 12/12/2026 | Claude (Anthropic), assistente de programação | Exploração dos dados, planejamento (PRD, Spec OpenSpec), código do sistema, testes e rascunho deste capítulo | Aceitos após revisão. Alterados durante o trabalho: imputação local, quantidade por simulação, risco após a chegada, sementes comuns (Apêndice B, RPI) | 40 testes; conferência manual das amostras (Tabela 2); leitura dos JSON de saída; números do texto conferidos com `saidas/` |
| 12/12/2026 | Claude, subagente de pesquisa | Busca e download de PDFs abertos das referências | Aceitas só as referências com PDF baixado e texto conferido; descartadas as sem PDF aberto (ex.: Tashman, 2000; Metropolis e Ulam, 1949) | Extração do texto dos PDFs e conferência das páginas citadas |
| 12/12/2026 | Claude, com as skills OpenSpec e GrillMe | Entrevista sobre as decisões do trabalho (fontes, norma de citação, layout, tela, repositório) e planejamento e implementação da tela de demonstração | Decisões tomadas pelos alunos; a skill só formulou as perguntas e as alternativas | Revisão das respostas; tela testada com as capturas e o teste de falha da API |
| [data] | Gemini (`gemini-3.5-flash-lite`) | Agente do sistema: interpretar perguntas e redigir respostas | [a preencher após a execução com a chave] | Verificação automática de números; comparação com o JSON |

Fonte: elaborada pelos autores. *A equipe deve revisar e completar esta tabela com o próprio uso.*
