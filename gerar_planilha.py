#!/usr/bin/env python3
"""Gera a planilha Excel com fórmulas vivas, a partir de dados_limpos/.

Abas: Leia-me, Dados, Mensal, Previsão 2027, Devoluções, Log de limpeza.
Valores de entrada em azul; fórmulas em preto. Nada é colado calculado: a planilha recalcula.
"""
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill

RAIZ = Path(__file__).resolve().parent.parent
LIMPOS = RAIZ / "dados_limpos"
SAIDA = RAIZ / "planilha" / "Vendas_Faturamento_2022_2027_ficticio.xlsx"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
ANOS = [2022, 2023, 2024, 2025, 2026]
AZUL = Font(color="0000FF")
NEGRITO = Font(bold=True)
CABECALHO = PatternFill("solid", fgColor="DDE6F0")
BRL = '"R$" #,##0'
PCT = '0.00%'


def cabecalho(ws, linha, valores):
    for i, v in enumerate(valores, start=1):
        c = ws.cell(linha, i, v)
        c.font = NEGRITO
        c.fill = CABECALHO


def largura(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def aba_leia_me(wb):
    ws = wb.active
    ws.title = "Leia-me"
    linhas = [
        "Vendas e faturamento de uma indústria cerâmica fictícia, 2022 a 2026, com projeção de 2027",
        "",
        "Todos os valores são fictícios. Os dados brutos passaram por limpeza (ver aba Log de limpeza).",
        "Valores em R$ (formato contábil). Azul = dado de entrada. Preto = fórmula.",
        "",
        "Abas:",
        "  Dados: totais anuais, devoluções, IPCA e fatores para preços de dez/2026.",
        "  Mensal: vendas e faturamento por mês e ano (base da sazonalidade).",
        "  Previsão 2027: tendência linear, crescimento composto e cenários anuais e mensais.",
        "  Devoluções: taxas históricas, taxas por cenário e valores líquidos de 2027.",
        "  Log de limpeza: cada problema encontrado e a ação tomada.",
        "",
        "Premissa a rever: o IPCA de 2026 (aba Dados, célula F9) é ilustrativo. Substituir pelo índice oficial.",
    ]
    for i, t in enumerate(linhas, start=1):
        ws.cell(i, 1, t)
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 110


def aba_dados(wb, modelo):
    ws = wb.create_sheet("Dados")
    ws["A1"] = "Dados anuais, devoluções e correção pelo IPCA"
    ws["A1"].font = Font(bold=True, size=13)
    cabecalho(ws, 4, ["Ano", "Vendas (R$)", "Faturamento (R$)", "Devoluções (R$)", "Taxa de devolução",
                      "IPCA do ano", "Fator para dez/2026", "Vendas em dez/2026", "Faturamento em dez/2026"])
    for i, a in enumerate(ANOS):
        r = 5 + i
        ws.cell(r, 1, a)
        ws.cell(r, 2, modelo["anual"]["vendas"][str(a)]).font = AZUL
        ws.cell(r, 3, modelo["anual"]["faturamento"][str(a)]).font = AZUL
        ws.cell(r, 4, modelo["anual"]["devolucoes"][str(a)]).font = AZUL
        ws.cell(r, 5, f"=D{r}/B{r}").number_format = PCT
        ws.cell(r, 6, modelo["ipca"][str(a)]).font = AZUL
        ws.cell(r, 6).number_format = PCT
        ws.cell(r, 7, f"=1+F{r}" if a == 2026 else f"=G{r + 1}*(1+F{r})").number_format = "0.0000"
        ws.cell(r, 8, f"=B{r}*G{r}").number_format = BRL
        ws.cell(r, 9, f"=C{r}*G{r}").number_format = BRL
        for col in (2, 3, 4):
            ws.cell(r, col).number_format = BRL
    ws["A11"] = "Inflação acumulada de 2022 a 2026 (IPCA do próprio ano incluído)"
    ws["G11"] = "=G5-1"
    ws["G11"].number_format = PCT
    ws["A12"] = "Crescimento real do faturamento de 2022 a 2026"
    ws["G12"] = "=(I9/I5)-1"
    ws["G12"].number_format = PCT
    ws["A14"] = "Fator = produto de (1 + IPCA) de cada ano até 2026. Ex.: fator de 2022 = (1+IPCA22)(1+IPCA23)(1+IPCA24)(1+IPCA25)(1+IPCA26)."
    ws["A15"] = "Premissa: IPCA de 2026 ilustrativo (4,50%). Substituir pelo índice oficial de dezembro."
    largura(ws, {"A": 12, "B": 18, "C": 18, "D": 18, "E": 16, "F": 12, "G": 18, "H": 20, "I": 22})
    grafico = BarChart()
    grafico.title = "Vendas, faturamento e devoluções por ano"
    dados = Reference(ws, min_col=2, max_col=4, min_row=4, max_row=9)
    grafico.add_data(dados, titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=1, min_row=5, max_row=9))
    grafico.height, grafico.width = 8, 16
    ws.add_chart(grafico, "B17")


def aba_mensal(wb, modelo):
    ws = wb.create_sheet("Mensal")
    ws["A1"] = "Vendas e faturamento por mês (R$)"
    ws["A1"].font = Font(bold=True, size=13)
    for bloco, (topo, chave) in enumerate((("Vendas", "vendas"), ("Faturamento", "faturamento"))):
        base = 3 if bloco == 0 else 19
        ws.cell(base, 1, topo).font = NEGRITO
        cabecalho(ws, base + 1, ["Mês"] + [str(a) for a in ANOS])
        for m in range(12):
            r = base + 2 + m
            ws.cell(r, 1, MESES[m])
            for j, a in enumerate(ANOS):
                ws.cell(r, 2 + j, modelo["mensal_historico"][chave][str(a)][m]).font = AZUL
                ws.cell(r, 2 + j).number_format = BRL
        tot = base + 14
        ws.cell(tot, 1, "Total").font = NEGRITO
        for j in range(5):
            col = chr(ord("B") + j)
            ws.cell(tot, 2 + j, f"=SUM({col}{base + 2}:{col}{base + 13})").number_format = BRL
    largura(ws, {"A": 12, "B": 18, "C": 18, "D": 18, "E": 18, "F": 18})


def aba_previsao(wb):
    ws = wb.create_sheet("Previsão 2027")
    ws["A1"] = "Projeção de 2027: tendência, crescimento composto e cenários"
    ws["A1"].font = Font(bold=True, size=13)
    cabecalho(ws, 4, ["Ano", "Vendas (R$)", "Faturamento (R$)"])
    for i, a in enumerate(ANOS):
        r = 5 + i
        ws.cell(r, 1, a)
        ws.cell(r, 2, f"=Dados!B{r}").number_format = BRL
        ws.cell(r, 3, f"=Dados!C{r}").number_format = BRL
    cabecalho(ws, 11, ["Método 2027", "Vendas (R$)", "Faturamento (R$)", "Como é calculado"])
    ws["A12"] = "Tendência linear (2022 a 2026)"
    ws["B12"] = "=FORECAST(2027,B5:B9,A5:A9)"
    ws["C12"] = "=FORECAST(2027,C5:C9,A5:A9)"
    ws["D12"] = "Reta de mínimos quadrados ajustada aos 5 anos; prevê o ano 2027"
    ws["A13"] = "Crescimento composto (CAGR 2022 a 2026)"
    ws["B13"] = "=B9*(B9/B5)^(1/4)"
    ws["C13"] = "=C9*(C9/C5)^(1/4)"
    ws["D13"] = "2026 x (1 + taxa média anual de 2022 a 2026)"
    cabecalho(ws, 15, ["Cenário 2027 (anual)", "Vendas (R$)", "Faturamento (R$)", "Critério"])
    ws["A16"] = "Conservador"; ws["B16"] = "=MIN(B12:B13)"; ws["C16"] = "=MIN(C12:C13)"; ws["D16"] = "Menor entre os dois métodos"
    ws["A17"] = "Base"; ws["B17"] = "=AVERAGE(B12:B13)"; ws["C17"] = "=AVERAGE(C12:C13)"; ws["D17"] = "Média dos dois métodos"
    ws["A18"] = "Desafiador"; ws["B18"] = "=MAX(B12:B13)"; ws["C18"] = "=MAX(C12:C13)"; ws["D18"] = "Maior entre os dois métodos"
    for r in range(12, 19):
        for col in "BC":
            ws[f"{col}{r}"].number_format = BRL
    cabecalho(ws, 20, ["Mês 2027", "Participação vendas", "Participação faturamento",
                       "Vendas conservador", "Vendas base", "Vendas desafiador",
                       "Faturamento conservador", "Faturamento base", "Faturamento desafiador"])
    for m in range(12):
        r = 21 + m
        ws.cell(r, 1, MESES[m] + "/27")
        ws.cell(r, 2, f"=AVERAGE(Mensal!C{5 + m}/Mensal!C$17,Mensal!D{5 + m}/Mensal!D$17,"
                      f"Mensal!E{5 + m}/Mensal!E$17,Mensal!F{5 + m}/Mensal!F$17)").number_format = PCT
        ws.cell(r, 3, f"=AVERAGE(Mensal!C{21 + m}/Mensal!C$33,Mensal!D{21 + m}/Mensal!D$33,"
                      f"Mensal!E{21 + m}/Mensal!E$33,Mensal!F{21 + m}/Mensal!F$33)").number_format = PCT
        ws.cell(r, 4, f"=$B$16*B{r}"); ws.cell(r, 5, f"=$B$17*B{r}"); ws.cell(r, 6, f"=$B$18*B{r}")
        ws.cell(r, 7, f"=$C$16*C{r}"); ws.cell(r, 8, f"=$C$17*C{r}"); ws.cell(r, 9, f"=$C$18*C{r}")
        for col in range(4, 10):
            ws.cell(r, col).number_format = BRL
    ws["A33"] = "Total 2027"; ws["A33"].font = NEGRITO
    for col in "BCDEFGHI":
        ws[f"{col}33"] = f"=SUM({col}21:{col}32)"
        ws[f"{col}33"].number_format = PCT if col in "BC" else BRL
    ws["A34"] = "Participação mensal = média, em 2023 a 2026, da fração de cada mês no total do ano."
    grafico = LineChart()
    grafico.title = "Vendas 2027 por mês e cenário (bruto, antes de devoluções)"
    grafico.add_data(Reference(ws, min_col=4, max_col=6, min_row=20, max_row=32), titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=1, min_row=21, max_row=32))
    grafico.height, grafico.width = 8, 18
    ws.add_chart(grafico, "K4")
    largura(ws, {"A": 34, "B": 20, "C": 22, "D": 24, "E": 18, "F": 18, "G": 22, "H": 18, "I": 20})


def aba_devolucoes(wb):
    ws = wb.create_sheet("Devoluções")
    ws["A1"] = "Devoluções: taxa histórica, cenários e valores líquidos"
    ws["A1"].font = Font(bold=True, size=13)
    cabecalho(ws, 4, ["Ano", "Vendas (R$)", "Devoluções (R$)", "Taxa"])
    for i in range(5):
        r = 5 + i
        ws.cell(r, 1, ANOS[i])
        ws.cell(r, 2, f"=Dados!B{r}").number_format = BRL
        ws.cell(r, 3, f"=Dados!D{r}").number_format = BRL
        ws.cell(r, 4, f"=C{r}/B{r}").number_format = PCT
    cabecalho(ws, 11, ["Cenário", "Taxa", "Critério"])
    ws["A12"] = "Conservador"; ws["B12"] = "=MAX(D5:D9)"; ws["C12"] = "Maior taxa anual de 2022 a 2026"
    ws["A13"] = "Base"; ws["B13"] = "=SUM(C5:C9)/SUM(B5:B9)"; ws["C13"] = "Taxa média ponderada de 2022 a 2026"
    ws["A14"] = "Desafiador"; ws["B14"] = "=MIN(D5:D9)"; ws["C14"] = "Menor taxa anual de 2022 a 2026"
    for r in (12, 13, 14):
        ws[f"B{r}"].number_format = PCT
    cabecalho(ws, 16, ["Cenário 2027 (anual)", "Vendas bruta", "Devolução vendas", "Vendas líquidas",
                       "Faturamento bruto", "Devolução faturamento", "Faturamento líquido"])
    for i, (nome, pr, tr) in enumerate([("Conservador", 16, 12), ("Base", 17, 13), ("Desafiador", 18, 14)]):
        r = 17 + i
        ws.cell(r, 1, nome)
        ws.cell(r, 2, f"='Previsão 2027'!B{pr}")
        ws.cell(r, 3, f"=B{r}*$B${tr}")
        ws.cell(r, 4, f"=B{r}-C{r}")
        ws.cell(r, 5, f"='Previsão 2027'!C{pr}")
        ws.cell(r, 6, f"=E{r}*$B${tr}")
        ws.cell(r, 7, f"=E{r}-F{r}")
        for col in range(2, 8):
            ws.cell(r, col).number_format = BRL
    cabecalho(ws, 21, ["Mês 2027", "Vendas líq. conservador", "Vendas líq. base", "Vendas líq. desafiador",
                       "Devolução vendas (base)", "Fat. líq. conservador", "Fat. líq. base",
                       "Fat. líq. desafiador", "Devolução faturamento (base)"])
    for m in range(12):
        r, p = 22 + m, 21 + m
        ws.cell(r, 1, MESES[m] + "/27")
        formulas = [f"='Previsão 2027'!D{p}*(1-$B$12)", f"='Previsão 2027'!E{p}*(1-$B$13)",
                    f"='Previsão 2027'!F{p}*(1-$B$14)", f"='Previsão 2027'!E{p}*$B$13",
                    f"='Previsão 2027'!G{p}*(1-$B$12)", f"='Previsão 2027'!H{p}*(1-$B$13)",
                    f"='Previsão 2027'!I{p}*(1-$B$14)", f"='Previsão 2027'!H{p}*$B$13"]
        for j, f in enumerate(formulas):
            ws.cell(r, 2 + j, f).number_format = BRL
    ws["A34"] = "Total 2027"; ws["A34"].font = NEGRITO
    for col in "BCDEFGHI":
        ws[f"{col}34"] = f"=SUM({col}22:{col}33)"
        ws[f"{col}34"].number_format = BRL
    ws["A36"] = "Premissa: o faturamento usa a mesma taxa de devolução das vendas do mesmo cenário."
    largura(ws, {"A": 22, "B": 20, "C": 20, "D": 20, "E": 22, "F": 22, "G": 20, "H": 20, "I": 24})


def aba_log(wb):
    ws = wb.create_sheet("Log de limpeza")
    ws["A1"] = "Registro de limpeza dos dados brutos"
    ws["A1"].font = Font(bold=True, size=13)
    with open(LIMPOS / "log_limpeza.csv", encoding="utf-8") as f:
        linhas = list(csv.reader(f))
    cabecalho(ws, 3, linhas[0])
    for i, linha in enumerate(linhas[1:], start=4):
        for j, v in enumerate(linha, start=1):
            ws.cell(i, j, v)
    largura(ws, {"A": 22, "B": 22, "C": 10, "D": 40, "E": 40, "F": 20, "G": 24})


def main():
    modelo = json.loads((LIMPOS / "modelo.json").read_text(encoding="utf-8"))
    wb = Workbook()
    aba_leia_me(wb)
    aba_dados(wb, modelo)
    aba_mensal(wb, modelo)
    aba_previsao(wb)
    aba_devolucoes(wb)
    aba_log(wb)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SAIDA)
    print("Planilha gerada em", SAIDA)


if __name__ == "__main__":
    main()
