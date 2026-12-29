# Metodologia

Este documento explica como os dados são limpos, como os valores são corrigidos pela inflação e como a projeção de 2027 é calculada. Todos os dados do projeto são fictícios. O cenário imita uma indústria de revestimentos cerâmicos, com vendas concentradas no segundo semestre, quando as obras aceleram.

## 1. Escopo

- Período: 2022 a 2026, com dezembro de 2026 considerado fechado.
- Vendas: resultado de vendas sem deduções.
- Faturamento: resultado com deduções (descontos e impostos sobre venda).
- Devoluções: lançamentos mensais de devolução, incluindo estornos.
- Projeção: 2027, mensal, em três cenários.

Anos de 2020 e 2021 existem nos arquivos de origem, mas ficam fora do escopo. Eles são registrados no log e descartados.

## 2. Os dados brutos

Os três arquivos em `dados_brutos/` foram gerados para reproduzir problemas comuns de exportações corporativas:

| Arquivo | Estrutura | Problemas incluídos |
|---|---|---|
| `vendas_orcamento.xlsx` | Matriz ano x mês, com coluna de total | Linha oculta de ajuste, cópia de linha, número como texto, erro `#REF!`, anos fora do escopo |
| `faturamento.xlsx` | Matriz ano x mês, com coluna de total | Valor fora de escala (um mês digitado com um zero a mais), anos fora do escopo |
| `devolucoes.xlsx` | Lista longa: competência, valor, tipo | Linhas fora de ordem, duplicata exata, estorno com sinal negativo |

Os nomes de abas e colunas também mudam entre arquivos reais de empresas. Por isso o script de limpeza lê as abas pelo nome e localiza o cabeçalho pela palavra "Ano", e não pela posição.

## 3. Limpeza

O script `pipeline/limpeza.py` aplica as regras abaixo, nesta ordem. Cada ação gera uma linha em `docs/log_limpeza.md`.

1. **Linhas ocultas e cópias.** A linha oculta de ajuste de câmbio não é venda, então é descartada. A linha "2024 (cópia)" repete uma linha já existente, então também sai.
2. **Rótulos que não são ano.** Qualquer rótulo que não seja um ano é descartado e registrado.
3. **Anos fora do escopo.** 2020 e 2021 ficam de fora.
4. **Texto no lugar de número.** Valores em formato brasileiro (`8.008.810,20`) gravados como texto são convertidos. O formato é reconhecido pelo separador de milhar e pela vírgula decimal.
5. **Erro ou célula vazia.** Um mês com `#REF!` é recuperado pelo total anual da própria planilha: `mês = total anual − soma dos outros meses`. Só é usado quando os outros onze meses estão válidos.
6. **Valor fora de escala.** Um mês é suspeito quando passa de 4 vezes, ou fica abaixo de 1/4, da mediana do mesmo mês nos outros anos. Ele é corrigido pelo mesmo caminho do item 5, mas só se o valor recalculado ficar dentro da faixa plausível. Caso contrário, fica marcado para revisão com a origem.
7. **Duplicatas.** Uma linha de devolução repetida com o mesmo valor é removida. Repetida com valor diferente, vira conflito e é marcada para revisão.
8. **Estornos.** Devoluções com valor negativo são mantidas, porque reduzem as devoluções líquidas do mês.
9. **Conferência final.** A soma dos meses limpos é comparada com o total informado no arquivo. A tolerância é de 0,5%. Todas as conferências do conjunto de exemplo ficaram com diferença zero.

No conjunto de exemplo, o log tem 21 registros: 4 anos fora do escopo, 2 linhas descartadas (oculta e cópia), 1 texto convertido, 1 célula recuperada pelo total, 1 valor fora de escala corrigido, 1 duplicata e 1 estorno mantido.

## 4. Correção pela inflação

Para comparar anos diferentes, cada valor é levado a preços de dezembro de 2026.

**Fator do ano Y:**

    fator(Y) = (1 + IPCA_Y) × (1 + IPCA_Y+1) × ... × (1 + IPCA_2026)

O IPCA do próprio ano entra no fator. Com isso, o valor de um ano é tratado como se estivesse em preços do início do ano, e o fator leva esse valor até dezembro de 2026.

**Valor real:**

    valor_real(Y) = valor_nominal(Y) × fator(Y)

**Inflação acumulada de 2022 a 2026:**

    IPCA acumulado = fator(2022) − 1

Para o exemplo, com IPCA de 5,79% (2022), 4,62% (2023), 4,83% (2024), 4,26% (2025) e 4,50% (2026, ilustrativo), o acumulado é de 26,4%.

Índices de 2022 a 2025 são os do IBGE, por serem públicos. O IPCA de 2026 é uma premissa ilustrativa, identificada no código e na planilha. Para um caso real, ele deve ser trocado pelo índice oficial de dezembro de 2026.

**Limitação da convenção.** Um valor anual é, na prática, uma média do ano, e não um valor de janeiro. Usar o IPCA cheio de cada ano superestima a correção em cerca de meio ano de inflação. A diferença é de alguns pontos percentuais no resultado. Uma alternativa é usar o IPCA de meio ano, que é mais precisa e exige apenas trocar o expoente do fator.

## 5. Projeção de 2027

A projeção anual é feita sobre a série de 2022 a 2026, nominal, com dois métodos.

**Tendência linear.** Reta de mínimos quadrados sobre os cinco anos, com x = 0 para 2022 e x = 5 para 2027:

    b = Σ (x − x̄)(y − ȳ) / Σ (x − x̄)²
    previsão_2027 = ȳ + b × (5 − x̄)

**Crescimento composto.** Taxa média anual de 2022 a 2026 aplicada uma vez sobre 2026:

    CAGR = (valor_2026 / valor_2022)^(1/4) − 1
    previsão_2027 = valor_2026 × (1 + CAGR)

**Cenários.** Os dois métodos definem a faixa:

| Cenário | Regra | Leitura |
|---|---|---|
| Conservador | menor entre os dois métodos | cenário de menor crescimento |
| Base | média dos dois métodos | cenário central |
| Desafiador | maior entre os dois métodos | cenário de maior crescimento |

Os nomes foram escolhidos para uma apresentação à diretoria, no lugar de pessimista, mediano e otimista.

**Distribuição mensal.** O total do cenário é distribuído pela sazonalidade média de cada mês, calculada sobre 2023 a 2026:

    participação(mês) = média, em 2023 a 2026, de [valor do mês ÷ total do ano]
    valor_mensal_2027 = total_cenário × participação(mês)

Como cada ano soma 100%, a média também soma 100%.

## 6. Devoluções

A taxa de devolução é calculada sobre as vendas de cada ano fechado:

    taxa(Y) = devoluções(Y) ÷ vendas(Y)

Os cenários usam taxas de 2022 a 2026:

| Cenário | Taxa | Regra |
|---|---|---|
| Conservador | maior taxa anual | pior caso histórico |
| Base | média ponderada | soma das devoluções ÷ soma das vendas |
| Desafiador | menor taxa anual | melhor caso histórico |

Para 2027, cada mês aplica a taxa do cenário:

    devolução_mês = valor_bruto_mês × taxa
    valor_líquido_mês = valor_bruto_mês × (1 − taxa)

O faturamento usa a mesma taxa das vendas. Essa é uma premissa de simplificação. Em um caso real, seria preciso medir as devoluções sobre faturamento separadamente.

## 7. Limitações

- **Dados fictícios.** Os valores são gerados com ruído aleatório em torno de uma tendência. Não representam nenhuma empresa.
- **Poucos anos.** Cinco anos de histórico são pouco para estimar tendência e sazonalidade com segurança. A faixa de cenários é uma forma de expressar essa incerteza.
- **Tendência linear.** Não captura ciclos de obras, mudanças de preço, lançamentos de produto ou crises de setor.
- **IPCA de 2026 ilustrativo.** Afeta os valores reais, mas não a projeção nominal de 2027.
- **Convenção de preços.** Veja a limitação no item 4.
- **Devoluções sobre faturamento.** Usa a mesma taxa das vendas (item 6).

## 8. Como reproduzir

```bash
pip install -r requirements.txt
./run_all.sh
```

A ordem é: gerar os dados fictícios, limpar, modelar, gerar a planilha e gerar o dashboard. Os testes ficam em `tests/` e podem ser executados com `pytest`.
