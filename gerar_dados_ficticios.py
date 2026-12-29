#!/usr/bin/env python3
"""Gera planilhas brutas FICTÍCIAS, com os problemas típicos de arquivos corporativos.

Empresa, valores e nomes são inventados. A sazonalidade segue o padrão de
revestimentos cerâmicos: vendas mais fortes no 2º semestre, quando as obras aceleram.
Os problemas de propósito (texto no lugar de número, erro #REF!, linha oculta,
cópia antiga, valor fora de escala, estorno) existem para testar a limpeza.
"""
import random
from pathlib import Path

import openpyxl

SEMENTE = 2026
ANOS = list(range(2020, 2027))  # 2020-2021 existem na origem, mas ficam fora do escopo
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
SAZONALIDADE = [6.0, 7.0, 8.5, 8.0, 8.5, 8.0, 8.5, 9.0, 9.5, 9.5, 9.0, 8.5]  # % do ano, soma 100
CRESCIMENTO = {2021: 1.14, 2022: 1.12, 2023: 1.02, 2024: 1.13, 2025: 1.12, 2026: 1.02}
TAXA_DEVOLUCAO = {2022: 0.020, 2023: 0.014, 2024: 0.019, 2025: 0.026, 2026: 0.038}
DESTINO = Path(__file__).resolve().parent.parent / "dados_brutos"


def formato_brasil(v):
    """Número como texto no padrão brasileiro (1.234.567,89), como se viesse de exportação."""
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_series(rng):
    vendas = {2020: 70_000_000.0}
    for ano in ANOS[1:]:
        vendas[ano] = vendas[ano - 1] * CRESCIMENTO[ano] * rng.uniform(0.98, 1.02)
    vendas_mes, fat_mes, dev_mes = {}, {}, {}
    for ano in ANOS:
        bruto = [vendas[ano] * p / 100 * rng.uniform(0.95, 1.05) for p in SAZONALIDADE]
        ajuste = vendas[ano] / sum(bruto)
        vendas_mes[ano] = [v * ajuste for v in bruto]  # total anual fica exatamente em vendas[ano]
        fat_mes[ano] = [v * rng.uniform(0.965, 0.985) for v in vendas_mes[ano]]
        if ano in TAXA_DEVOLUCAO:
            dev_mes[ano] = [v * TAXA_DEVOLUCAO[ano] * rng.uniform(0.7, 1.3) for v in vendas_mes[ano]]
    return vendas_mes, fat_mes, dev_mes


def escrever_vendas(vendas_mes, rng):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Vendas PB"
    ws["A1"] = "Resultado de vendas consolidado (R$) - arquivo de exemplo"
    ws.append([])
    ws.append(["Ano"] + MESES + ["Total"])
    for ano in ANOS:
        linha = [str(ano)] + list(vendas_mes[ano]) + [sum(vendas_mes[ano])]
        if ano == 2022:  # mês gravado como texto, no padrão brasileiro
            linha[11] = formato_brasil(vendas_mes[ano][10])
        if ano == 2025:  # erro de fórmula copiado de outra planilha
            linha[12] = "#REF!"
        ws.append(linha)
        if ano == 2024:  # cópia antiga da mesma linha, colada depois
            ws.append([str(ano) + " (cópia)"] + list(vendas_mes[ano]) + [sum(vendas_mes[ano])])
    ws.append(["Ajuste de câmbio (não é venda)"] + [rng.uniform(-5e4, 5e4) for _ in range(12)] + [0])
    ws.row_dimensions[ws.max_row].hidden = True
    wb.save(DESTINO / "vendas_orcamento.xlsx")


def escrever_faturamento(fat_mes):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Fat. Com Ded"
    ws["A1"] = "Faturamento com deduções (R$) - arquivo de exemplo"
    ws.append([])
    ws.append(["Ano"] + MESES + ["Total"])
    for ano in ANOS:
        meses = list(fat_mes[ano])
        if ano == 2025:  # março digitado com um zero a mais
            meses[2] = meses[2] * 10
        ws.append([str(ano)] + meses + [sum(fat_mes[ano])])  # total na planilha está certo
    wb.save(DESTINO / "faturamento.xlsx")


def escrever_devolucoes(dev_mes):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Devoluções"
    ws.append(["Competência", "Valor (R$)", "Tipo"])
    linhas = []
    for ano in sorted(dev_mes):
        for i, v in enumerate(dev_mes[ano]):
            tipo = "Devolução"
            if ano == 2024 and i == 5:  # estorno de devolução lançado com sinal negativo
                v, tipo = -abs(v) * 0.4, "Estorno"
            linhas.append([f"{i + 1:02d}/{ano}", round(v, 2), tipo])
    rng = random.Random(SEMENTE + 1)
    rng.shuffle(linhas)  # exportação sem ordem
    linhas.append(list(linhas[7]))  # linha duplicada
    for linha in linhas:
        ws.append(linha)
    wb.save(DESTINO / "devolucoes.xlsx")


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEMENTE)
    vendas_mes, fat_mes, dev_mes = gerar_series(rng)
    escrever_vendas(vendas_mes, rng)
    escrever_faturamento(fat_mes)
    escrever_devolucoes(dev_mes)
    print("Arquivos brutos fictícios gerados em", DESTINO)


if __name__ == "__main__":
    main()
