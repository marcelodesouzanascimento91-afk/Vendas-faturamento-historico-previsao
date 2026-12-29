#!/usr/bin/env python3
"""Modelo: correção pela inflação, projeção de 2027 e devoluções.

Entrada: dados_limpos/anual.csv e dados_limpos/*_mensal.csv
Saída:   dados_limpos/modelo.json (usado pela planilha, pelo dashboard e pelos testes)

Convenção de preços: todos os valores são levados a preços de dezembro de 2026.
O fator de um ano Y é o produto de (1 + IPCA) de Y até 2026, incluindo o IPCA do próprio ano.
"""
import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LIMPOS = RAIZ / "dados_limpos"
ANOS = [2022, 2023, 2024, 2025, 2026]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# IPCA anual. 2022 a 2025: índices oficiais do IBGE (públicos).
# 2026: PREMISSA ILUSTRATIVA. Substituir pelo índice oficial de dezembro de 2026 quando disponível.
IPCA = {2022: 0.0579, 2023: 0.0462, 2024: 0.0483, 2025: 0.0426, 2026: 0.0450}


def ler_csv(nome):
    with open(LIMPOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def regressao_linear(xs, ys, x_alvo):
    """Mínimos quadrados simples: retorna o valor previsto em x_alvo."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my + b * (x_alvo - mx), b


def cenarios(serie):
    """Série anual 2022-2026 -> projeção 2027 pelos dois métodos e pelos três cenários."""
    valores = [serie[a] for a in ANOS]
    xs = list(range(len(ANOS)))
    linear, inclinacao = regressao_linear(xs, valores, len(ANOS))
    cagr = (valores[-1] / valores[0]) ** (1 / (len(ANOS) - 1)) - 1
    composto = valores[-1] * (1 + cagr)
    return {
        "linear": linear, "composto": composto, "cagr": cagr, "inclinacao": inclinacao,
        "conservador": min(linear, composto), "base": (linear + composto) / 2,
        "desafiador": max(linear, composto),
    }


def sazonalidade(mensal):
    """Participação média de cada mês nos anos 2023 a 2026 (cada ano soma 100%)."""
    anos = [2023, 2024, 2025, 2026]
    return [sum(mensal[a][m] / sum(mensal[a]) for a in anos) / len(anos) for m in range(12)]


def main():
    anual = {int(r["ano"]): r for r in ler_csv("anual.csv")}
    vendas_m = {a: [0.0] * 12 for a in ANOS}
    fat_m = {a: [0.0] * 12 for a in ANOS}
    for r in ler_csv("vendas_mensal.csv"):
        vendas_m[int(r["ano"])][int(r["mes_num"]) - 1] = float(r["valor_brl"])
    for r in ler_csv("faturamento_mensal.csv"):
        fat_m[int(r["ano"])][int(r["mes_num"]) - 1] = float(r["valor_brl"])

    vendas = {a: float(anual[a]["vendas_brl"]) for a in ANOS}
    fat = {a: float(anual[a]["faturamento_brl"]) for a in ANOS}
    dev = {a: float(anual[a]["devolucoes_brl"]) for a in ANOS}

    # Inflação: fator de cada ano para preços de dez/2026
    fator = {}
    for a in ANOS:
        f = 1.0
        for k in range(a, 2027):
            f *= 1 + IPCA[k]
        fator[a] = f
    ipca_acumulado = fator[2022] - 1

    # Devoluções: taxa histórica e taxas dos cenários
    taxa_ano = {a: dev[a] / vendas[a] for a in ANOS}
    taxas = {
        "conservador": max(taxa_ano.values()),
        "base": sum(dev.values()) / sum(vendas.values()),
        "desafiador": min(taxa_ano.values()),
    }

    # Projeção 2027
    proj_v, proj_f = cenarios(vendas), cenarios(fat)
    share_v, share_f = sazonalidade(vendas_m), sazonalidade(fat_m)
    mensal_proj = {"vendas": {}, "faturamento": {}}
    for nome, share, proj in (("vendas", share_v, proj_v), ("faturamento", share_f, proj_f)):
        for c in ("conservador", "base", "desafiador"):
            bruto = [proj[c] * s for s in share]
            mensal_proj[nome][c] = {
                "bruto": bruto,
                "devolucao": [b * taxas[c] for b in bruto],
                "liquido": [b * (1 - taxas[c]) for b in bruto],
            }

    modelo = {
        "anos": ANOS, "meses": MESES, "ipca": IPCA, "fator": fator, "ipca_acumulado": ipca_acumulado,
        "anual": {"vendas": vendas, "faturamento": fat, "devolucoes": dev, "taxa_ano": taxa_ano},
        "vendas_real": {a: vendas[a] * fator[a] for a in ANOS},
        "faturamento_real": {a: fat[a] * fator[a] for a in ANOS},
        "mensal_historico": {"vendas": vendas_m, "faturamento": fat_m},
        "taxas": taxas,
        "projecao_anual": {"vendas": proj_v, "faturamento": proj_f},
        "sazonalidade": {"vendas": share_v, "faturamento": share_f},
        "projecao_mensal": mensal_proj,
    }
    (LIMPOS / "modelo.json").write_text(json.dumps(modelo, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Modelo gerado em dados_limpos/modelo.json")
    print(f"Inflação acumulada 2022 a 2026: {ipca_acumulado:.2%}")
    print("Taxas de devolução:", {k: f"{v:.2%}" for k, v in taxas.items()})
    print("Projeção 2027 vendas (cons/base/des):", [round(proj_v[c] / 1e6, 2) for c in ("conservador", "base", "desafiador")])


if __name__ == "__main__":
    main()
