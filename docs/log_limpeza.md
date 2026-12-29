# Log de limpeza

Gerado por `pipeline/limpeza.py`. Cada linha é uma ação tomada sobre os dados brutos.

| Arquivo | Ano | Mês | Problema | Ação | Antes | Depois |
|---|---|---|---|---|---|---|
| vendas_orcamento.xlsx | 2020 | - | ano fora do escopo (antes de 2022) | descartado |  |  |
| vendas_orcamento.xlsx | 2021 | - | ano fora do escopo (antes de 2022) | descartado |  |  |
| vendas_orcamento.xlsx | 2024 (cópia) | - | cópia de linha já existente | descartada |  |  |
| vendas_orcamento.xlsx | Ajuste de câmbio (não é venda) | - | linha oculta | descartada (não é venda) |  |  |
| vendas_orcamento.xlsx | 2022 | Nov | número gravado como texto | convertido para número | 8.008.810,20 | 8.008.810,20 |
| vendas_orcamento.xlsx | 2025 | Dez | valor faltante (#REF!) | recuperado: total anual - soma dos outros meses | célula com erro | 9.255.159,64 |
| faturamento.xlsx | 2020 | - | ano fora do escopo (antes de 2022) | descartado |  |  |
| faturamento.xlsx | 2021 | - | ano fora do escopo (antes de 2022) | descartado |  |  |
| faturamento.xlsx | 2025 | Mar | fora de escala (12.1x a mediana do mês) | corrigido pelo total anual | 99.380.920,96 | 9.938.092,10 |
| devolucoes.xlsx | 2024 | Jun | estorno lançado com sinal negativo | mantido (reduz as devoluções do mês) |  | -58.329,16 |
| devolucoes.xlsx | 2025 | Nov | linha duplicada exata | removida |  |  |
| vendas_orcamento.xlsx | 2022 | anual | conferência de total (vendas) | total confere com o arquivo | 88.023.195,25 | 88.023.195,26 (0.00%) |
| faturamento.xlsx | 2022 | anual | conferência de total (faturamento) | total confere com o arquivo | 86.062.845,65 | 86.062.845,65 (0.00%) |
| vendas_orcamento.xlsx | 2023 | anual | conferência de total (vendas) | total confere com o arquivo | 89.826.118,62 | 89.826.118,62 (0.00%) |
| faturamento.xlsx | 2023 | anual | conferência de total (faturamento) | total confere com o arquivo | 87.656.854,46 | 87.656.854,46 (0.00%) |
| vendas_orcamento.xlsx | 2024 | anual | conferência de total (vendas) | total confere com o arquivo | 102.965.167,02 | 102.965.167,02 (0.00%) |
| faturamento.xlsx | 2024 | anual | conferência de total (faturamento) | total confere com o arquivo | 100.672.599,09 | 100.672.599,09 (0.00%) |
| vendas_orcamento.xlsx | 2025 | anual | conferência de total (vendas) | total confere com o arquivo | 113.488.014,64 | 113.488.014,64 (0.00%) |
| faturamento.xlsx | 2025 | anual | conferência de total (faturamento) | total confere com o arquivo | 110.693.325,46 | 110.693.325,46 (0.00%) |
| vendas_orcamento.xlsx | 2026 | anual | conferência de total (vendas) | total confere com o arquivo | 114.476.496,38 | 114.476.496,38 (0.00%) |
| faturamento.xlsx | 2026 | anual | conferência de total (faturamento) | total confere com o arquivo | 111.896.094,02 | 111.896.094,02 (0.00%) |
