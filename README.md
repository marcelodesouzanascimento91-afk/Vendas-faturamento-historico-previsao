# Análise de vendas e faturamento com correção pela inflação e projeção de 2027

Projeto de análise de dados para uma indústria cerâmica fictícia. Os dados são sintéticos, mas o problema, a estrutura de períodos e a sazonalidade seguem o padrão de vendas de revestimentos cerâmicos, com alta no segundo semestre, quando as obras aceleram.

**Demonstração:** abra `dashboard/index.html` no navegador (modo escuro por padrão, com alternância de tema).

## O problema

A diretoria precisa responder duas perguntas:

1. O faturamento acompanhou a inflação entre 2022 e 2026?
2. Quanto deve ser vendido e faturado em 2027, com que faixa de incerteza?

Os dados de origem vêm de exportações de sistema, com problemas comuns: linhas ocultas, duplicatas, números gravados como texto, erros de fórmula, valores digitados com uma casa a mais e estornos com sinal invertido.

## O que o projeto faz

- **Limpeza auditável.** Cada correção gera uma linha em um log, com a origem, a regra aplicada e o valor antes e depois. Veja `docs/log_limpeza.md`.
- **Correção pela inflação.** Todos os valores são levados a preços de dezembro de 2026 com o IPCA acumulado.
- **Projeção de 2027.** Tendência linear e crescimento composto formam três cenários (conservador, base e desafiador), com distribuição mensal pela sazonalidade média.
- **Devoluções.** Taxa histórica de devolução aplicada aos três cenários, mostrando o efeito sobre o valor líquido.
- **Planilha com fórmulas.** Todos os números da análise podem ser conferidos e recalculados no Excel ou no LibreOffice.
- **Dashboard interativo.** Quatro seções: indicadores, histórico anual, comparação com a inflação, histórico mensal e projeção mensal de 2027.

## Principais resultados (dados fictícios)

| Indicador | Valor |
|---|---|
| Inflação acumulada 2022 a 2026 (IPCA) | 26,4% |
| Faturamento real 2022 a 2026 (preços de dez/2026) | cresceu acima da inflação |
| Vendas 2027, cenário conservador / base / desafiador | R$ 122,3 mi / R$ 123,5 mi / R$ 124,7 mi |
| Faturamento 2027, cenário conservador / base / desafiador | R$ 119,5 mi / R$ 120,7 mi / R$ 121,8 mi |
| Taxa de devolução, conservador / base / desafiador | 3,5% / 2,3% / 1,4% |

Os valores completos e o cálculo estão em `dados_limpos/modelo.json` e na aba "Previsão 2027" da planilha.

## Estrutura

```
dados_brutos/      arquivos de origem fictícios, com os problemas de propósito
dados_limpos/      séries tratadas (CSV), modelo em JSON e log de limpeza
pipeline/          scripts em ordem de execução
planilha/          planilha Excel com fórmulas
dashboard/         dashboard HTML único, sem dependências locais
docs/              metodologia, log de limpeza
tests/             testes de consistência entre dados, modelo, planilha e dashboard
```

## Como executar

```bash
pip install -r requirements.txt
./run_all.sh          # gera dados, limpa, modela, cria planilha e dashboard
pytest tests/         # verifica consistência
```

Para a verificação da planilha, é preciso ter o LibreOffice instalado (`soffice`). Sem ele, o teste correspondente é ignorado.

## Decisões de método

- **Dezembro de 2026 considerado fechado,** conforme o escopo do projeto.
- **IPCA do próprio ano entra no fator de correção.** Veja a limitação em `docs/metodologia.md`, item 4.
- **Projeção pela média de dois métodos.** A tendência linear e o crescimento composto dão uma faixa, e o cenário base é a média entre eles.
- **Devoluções sobre faturamento usam a mesma taxa das vendas.** É uma simplificação declarada.

Detalhes e fórmulas estão em [`docs/metodologia.md`](docs/metodologia.md).

## Limitações

- Dados fictícios, gerados com ruído em torno de uma tendência. Não representam nenhuma empresa real.
- Cinco anos de histórico são poucos para estimar tendência e sazonalidade com segurança. A faixa de cenários existe para expressar essa incerteza.
- O IPCA de 2026 é uma premissa ilustrativa, marcada no código, e deve ser substituído pelo índice oficial.
- A tendência linear não captura ciclos de obras, reajustes de preço ou lançamentos de produto.

## Tecnologias

Python (openpyxl, pytest), Excel com fórmulas, Chart.js para o dashboard, LibreOffice para recálculo de verificação.
