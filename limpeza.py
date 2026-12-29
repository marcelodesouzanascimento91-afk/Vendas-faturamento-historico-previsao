#!/usr/bin/env python3
"""Limpeza e padronização dos arquivos brutos.

Entrada: dados_brutos/*.xlsx (exportações com problemas, todas fictícias)
Saída:   dados_limpos/*.csv (tabelas padronizadas) e docs/log_limpeza.md (registro de cada ação)

Regras, na ordem em que são aplicadas:
1. Linhas ocultas, cópias de linhas existentes e rótulos que não são ano são descartadas.
2. Anos fora do escopo (antes de 2022) ficam de fora, mas são registrados.
3. Texto no formato brasileiro vira número. Erro (#REF!) ou célula vazia vira "faltante".
4. Mês faltante é recuperado pelo total anual da própria planilha: total - soma dos outros meses.
5. Mês fora de escala (mais de 4x ou menos de 1/4 da mediana do mesmo mês em outros anos)
   é corrigido pelo mesmo caminho, desde que o valor recalculado fique plausível.
6. Linha de devolução duplicada exata é removida. Duplicada com valor diferente gera conflito.
7. Estorno de devolução (valor negativo) é mantido, porque reduz as devoluções do mês.
8. Os totais anuais limpos são comparados com o total informado no arquivo.
"""
import csv
import statistics
from pathlib import Path

import openpyxl

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS, LIMPOS, DOCS = RAIZ / "dados_brutos", RAIZ / "dados_limpos", RAIZ / "docs"
ANO_INI, ANO_FIM = 2022, 2026
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
TOLERANCIA_TOTAL = 0.005  # 0,5%
FATOR_OUTLIER = 4.0
LOG = []


def registrar(arquivo, ano, mes, problema, acao, antes="", depois=""):
    LOG.append({"arquivo": arquivo, "ano": ano, "mes": mes, "problema": problema,
                "acao": acao, "antes": antes, "depois": depois})


def br(valor):
    """Formato brasileiro para exibir valores no log: 1.234.567,89."""
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def para_numero(valor):
    """Converte o valor bruto em float. Retorna None quando não é número (erro, vazio, texto)."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, str):
        s = valor.strip()
        if not s or s.startswith("#"):
            return None
        try:
            return float(s.replace(".", "").replace(",", "."))  # formato brasileiro: 1.234,56
        except ValueError:
            return None
    return None


def ler_vendas_ou_faturamento(caminho, aba, arquivo):
    """Lê a matriz ano x mês. Retorna {ano: ([valores brutos], total_bruto)} para anos no escopo."""
    ws = openpyxl.load_workbook(caminho, data_only=True)[aba]
    cabecalho, dados = None, {}
    for r in range(1, ws.max_row + 1):
        rotulo = ws.cell(r, 1).value
        if rotulo == "Ano":
            cabecalho = r
            continue
        if cabecalho is None or rotulo is None:
            continue
        texto = str(rotulo).strip()
        if ws.row_dimensions[r].hidden:
            registrar(arquivo, texto, "-", "linha oculta", "descartada (não é venda)")
            continue
        if "cópia" in texto:
            registrar(arquivo, texto, "-", "cópia de linha já existente", "descartada")
            continue
        if not texto.isdigit():
            registrar(arquivo, texto, "-", "rótulo não é ano", "descartada")
            continue
        ano = int(texto)
        if not ANO_INI <= ano <= ANO_FIM:
            registrar(arquivo, ano, "-", "ano fora do escopo (antes de 2022)", "descartado")
            continue
        meses = [ws.cell(r, c).value for c in range(2, 14)]
        dados[ano] = (meses, ws.cell(r, 14).value)
    return dados


def tratar_mensal(dados, arquivo):
    """Aplica as regras 3 a 5 e devolve {ano: [12 valores]} e {ano: origem por mês}."""
    valores, origem = {}, {}
    for ano, (meses, total_bruto) in dados.items():
        valores[ano], origem[ano] = [], []
        for i, bruto in enumerate(meses):
            v = para_numero(bruto)
            if isinstance(bruto, str) and v is not None:
                registrar(arquivo, ano, MESES[i], "número gravado como texto",
                          "convertido para número", bruto, f"{br(v)}")
                origem[ano].append("texto convertido")
            elif v is None:
                origem[ano].append("faltante")
            else:
                origem[ano].append("original")
            valores[ano].append(v)
    totais = {ano: para_numero(t) for ano, (_, t) in dados.items()}

    # regra 4: faltante recuperado pelo total anual
    for ano in valores:
        faltantes = [i for i, v in enumerate(valores[ano]) if v is None]
        for i in faltantes:
            outros = [v for j, v in enumerate(valores[ano]) if j != i]
            if totais[ano] is None or None in outros:
                registrar(arquivo, ano, MESES[i], "valor faltante (#REF!)", "não recuperável", "célula com erro", "")
                continue
            recuperado = totais[ano] - sum(outros)
            registrar(arquivo, ano, MESES[i], "valor faltante (#REF!)",
                      "recuperado: total anual - soma dos outros meses", "célula com erro", f"{br(recuperado)}")
            valores[ano][i] = recuperado
            origem[ano][i] = "recuperado pelo total"

    # regra 5: fora de escala em relação à mesma época de outros anos
    for i in range(12):
        historico = [valores[a][i] for a in valores if valores[a][i] is not None]
        mediana = statistics.median(historico)
        for ano in valores:
            v = valores[ano][i]
            if v is None or not (v / mediana > FATOR_OUTLIER or v / mediana < 1 / FATOR_OUTLIER):
                continue
            outros = [x for j, x in enumerate(valores[ano]) if j != i]
            novo = (totais[ano] - sum(outros)) if totais[ano] is not None else None
            fator = v / mediana
            if novo is not None and novo > 0 and 1 / FATOR_OUTLIER <= novo / mediana <= FATOR_OUTLIER:
                registrar(arquivo, ano, MESES[i], f"fora de escala ({fator:.1f}x a mediana do mês)",
                          "corrigido pelo total anual", f"{br(v)}", f"{br(novo)}")
                valores[ano][i] = novo
                origem[ano][i] = "outlier corrigido"
            else:
                registrar(arquivo, ano, MESES[i], f"fora de escala ({fator:.1f}x a mediana do mês)",
                          "não corrigido: revisar com a origem", f"{br(v)}", "")
    return valores, origem, totais


def ler_devolucoes(caminho, arquivo):
    ws = openpyxl.load_workbook(caminho, data_only=True)["Devoluções"]
    registros, vistos = {}, {}
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0] is None:
            continue
        mes_txt, valor_bruto, tipo = linha[0], linha[1], linha[2]
        mes, ano = (int(p) for p in str(mes_txt).split("/"))
        valor = para_numero(valor_bruto)
        if not ANO_INI <= ano <= ANO_FIM:
            registrar(arquivo, ano, MESES[mes - 1], "fora do escopo", "descartado")
            continue
        chave = (ano, mes)
        if chave in vistos:
            if vistos[chave] == valor:
                registrar(arquivo, ano, MESES[mes - 1], "linha duplicada exata", "removida")
            else:
                registrar(arquivo, ano, MESES[mes - 1], "duplicada com valor diferente",
                          "mantida a primeira; revisar", f"{br(valor)}", f"{br(vistos[chave])}")
            continue
        vistos[chave] = valor
        if tipo == "Estorno" and valor < 0:
            registrar(arquivo, ano, MESES[mes - 1], "estorno lançado com sinal negativo",
                      "mantido (reduz as devoluções do mês)", "", f"{br(valor)}")
        registros[chave] = valor
    faltando = [(a, m) for a in range(ANO_INI, ANO_FIM + 1) for m in range(1, 13) if (a, m) not in registros]
    if faltando:
        registrar(arquivo, "-", "-", f"{len(faltando)} meses sem registro", "revisar com a origem")
    return registros


def escrever_csv(nome, cabecalho, linhas):
    LIMPOS.mkdir(parents=True, exist_ok=True)
    with open(LIMPOS / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    arq_v, arq_f, arq_d = "vendas_orcamento.xlsx", "faturamento.xlsx", "devolucoes.xlsx"

    dv = ler_vendas_ou_faturamento(BRUTOS / arq_v, "Vendas PB", arq_v)
    vendas, orig_v, tot_v = tratar_mensal(dv, arq_v)
    df = ler_vendas_ou_faturamento(BRUTOS / arq_f, "Fat. Com Ded", arq_f)
    fat, orig_f, tot_f = tratar_mensal(df, arq_f)
    dev = ler_devolucoes(BRUTOS / arq_d, arq_d)

    linhas_v = [[a, i + 1, MESES[i], round(vendas[a][i], 2), orig_v[a][i]] for a in sorted(vendas) for i in range(12)]
    linhas_f = [[a, i + 1, MESES[i], round(fat[a][i], 2), orig_f[a][i]] for a in sorted(fat) for i in range(12)]
    linhas_d = [[a, m, MESES[m - 1], round(v, 2), "estorno" if v < 0 else "devolução"]
                for (a, m), v in sorted(dev.items())]
    escrever_csv("vendas_mensal.csv", ["ano", "mes_num", "mes", "valor_brl", "origem"], linhas_v)
    escrever_csv("faturamento_mensal.csv", ["ano", "mes_num", "mes", "valor_brl", "origem"], linhas_f)
    escrever_csv("devolucoes_mensal.csv", ["ano", "mes_num", "mes", "valor_brl", "tipo"], linhas_d)

    anual = []
    for a in range(ANO_INI, ANO_FIM + 1):
        v, f = sum(vendas[a]), sum(fat[a])
        d = sum(x for (ano, _), x in dev.items() if ano == a)
        anual.append([a, round(v, 2), round(f, 2), round(d, 2), round(d / v, 6)])
        for nome, soma, bruto in (("vendas", v, tot_v[a]), ("faturamento", f, tot_f[a])):
            dif = abs(soma - bruto) / bruto
            acao = "total confere com o arquivo" if dif <= TOLERANCIA_TOTAL else "diferença acima da tolerância"
            registrar(arquivo_de(nome), a, "anual", f"conferência de total ({nome})", acao,
                      f"{br(bruto)}", f"{br(soma)} ({dif:.2%})")
    escrever_csv("anual.csv", ["ano", "vendas_brl", "faturamento_brl", "devolucoes_brl", "taxa_devolucao"], anual)
    escrever_log()
    print(f"Limpeza concluída: {len(LOG)} registros no log. Tabelas em {LIMPOS}")


def arquivo_de(nome):
    return "vendas_orcamento.xlsx" if nome == "vendas" else "faturamento.xlsx"


def escrever_log():
    escrever_csv("log_limpeza.csv", ["arquivo", "ano", "mes", "problema", "acao", "antes", "depois"],
                 [[r["arquivo"], r["ano"], r["mes"], r["problema"], r["acao"], r["antes"], r["depois"]] for r in LOG])
    DOCS.mkdir(parents=True, exist_ok=True)
    linhas = ["# Log de limpeza", "",
              "Gerado por `pipeline/limpeza.py`. Cada linha é uma ação tomada sobre os dados brutos.", "",
              "| Arquivo | Ano | Mês | Problema | Ação | Antes | Depois |", "|---|---|---|---|---|---|---|"]
    for r in LOG:
        linhas.append(f"| {r['arquivo']} | {r['ano']} | {r['mes']} | {r['problema']} | {r['acao']} | {r['antes']} | {r['depois']} |")
    (DOCS / "log_limpeza.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
