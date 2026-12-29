"""Testes de consistência do projeto. Rodar com: pytest tests/"""
import csv
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
LIMPOS = RAIZ / "dados_limpos"
MODELO = json.loads((LIMPOS / "modelo.json").read_text(encoding="utf-8"))
ANOS = [str(a) for a in MODELO["anos"]]


def ler(nome):
    with open(LIMPOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_totais_anuais_batem_com_os_meses():
    for chave, nome in (("vendas", "vendas_mensal.csv"), ("faturamento", "faturamento_mensal.csv")):
        soma = {}
        for r in ler(nome):
            soma[r["ano"]] = soma.get(r["ano"], 0) + float(r["valor_brl"])
        for a in ANOS:
            assert soma[a] == pytest.approx(MODELO["anual"][chave][a], rel=1e-9)


def test_log_de_limpeza_confere_totais():
    for r in ler("log_limpeza.csv"):
        if r["problema"].startswith("conferência de total"):
            assert "confere" in r["acao"], r


def test_sazonalidade_soma_100_por_cento():
    for chave in ("vendas", "faturamento"):
        assert sum(MODELO["sazonalidade"][chave]) == pytest.approx(1.0, rel=1e-9)


def test_fatores_de_inflacao():
    ipca = {int(k): v for k, v in MODELO["ipca"].items()}
    assert MODELO["fator"]["2026"] == pytest.approx(1 + ipca[2026], rel=1e-12)
    produto = 1.0
    for a in range(2022, 2027):
        produto *= 1 + ipca[a]
    assert MODELO["fator"]["2022"] == pytest.approx(produto, rel=1e-12)
    assert MODELO["ipca_acumulado"] == pytest.approx(produto - 1, rel=1e-12)


@pytest.mark.parametrize("chave", ["vendas", "faturamento"])
def test_cenarios_em_ordem(chave):
    p = MODELO["projecao_anual"][chave]
    assert p["conservador"] <= p["base"] <= p["desafiador"]
    assert p["base"] == pytest.approx((p["linear"] + p["composto"]) / 2, rel=1e-12)


def test_taxas_de_devolucao():
    anual = MODELO["anual"]
    taxas = MODELO["taxas"]
    soma_dev = sum(float(anual["devolucoes"][a]) for a in ANOS)
    soma_ven = sum(float(anual["vendas"][a]) for a in ANOS)
    assert taxas["base"] == pytest.approx(soma_dev / soma_ven, rel=1e-12)
    assert taxas["desafiador"] <= taxas["base"] <= taxas["conservador"]


def test_mensal_liquido_mais_devolucao_igual_ao_bruto():
    for chave in ("vendas", "faturamento"):
        for c, dados in MODELO["projecao_mensal"][chave].items():
            for b, l, d in zip(dados["bruto"], dados["liquido"], dados["devolucao"]):
                assert l + d == pytest.approx(b, rel=1e-12)


def test_sem_caminhos_de_rede_ou_unidades_no_projeto():
    # Verificação genérica: nenhum caminho de unidade Windows (ex.: X:\) nos arquivos publicáveis.
    textos = []
    for pasta in ("pipeline", "docs", "dashboard", "tests"):
        for arq in (RAIZ / pasta).rglob("*"):
            if arq.is_file() and arq.suffix in {".py", ".md", ".html", ".txt", ".sh"}:
                textos.append(arq.read_text(encoding="utf-8", errors="ignore"))
    corpo = "\n".join(textos)
    assert not re.search(r"\b[A-Za-z]:\\\\", corpo)


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice não instalado")
def test_planilha_recalcula_igual_ao_modelo():
    import openpyxl

    origem = RAIZ / "planilha" / "Vendas_Faturamento_2022_2027_ficticio.xlsx"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp, str(origem)],
            check=True, capture_output=True, timeout=240,
        )
        wb = openpyxl.load_workbook(Path(tmp) / origem.name, data_only=True)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                assert not (isinstance(c.value, str) and c.value.startswith("#")), (ws.title, c.coordinate)
    p = wb["Previsão 2027"]
    for linha, chave in ((16, "conservador"), (17, "base"), (18, "desafiador")):
        assert p[f"B{linha}"].value == pytest.approx(MODELO["projecao_anual"]["vendas"][chave], rel=1e-9)
        assert p[f"C{linha}"].value == pytest.approx(MODELO["projecao_anual"]["faturamento"][chave], rel=1e-9)
    d = wb["Devoluções"]
    for linha, chave in ((12, "conservador"), (13, "base"), (14, "desafiador")):
        assert d[f"B{linha}"].value == pytest.approx(MODELO["taxas"][chave], rel=1e-9)
