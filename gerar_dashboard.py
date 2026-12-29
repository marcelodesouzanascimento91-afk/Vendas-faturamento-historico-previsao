#!/usr/bin/env python3
"""Gera o dashboard HTML (arquivo único, Chart.js) a partir de dados_limpos/modelo.json."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELO = RAIZ / "dados_limpos" / "modelo.json"
SAIDA = RAIZ / "dashboard" / "index.html"
MI = 1_000_000


def preparar(m):
    anos = [str(a) for a in m["anos"]]
    mi = lambda xs: [round(x / MI, 2) for x in xs]
    pa = m["anual"]
    dados = {
        "anos": anos,
        "meses": m["meses"],
        "vendas": mi([pa["vendas"][a] for a in anos]),
        "faturamento": mi([pa["faturamento"][a] for a in anos]),
        "devolucoes": mi([pa["devolucoes"][a] for a in anos]),
        "faturamento_real": mi([m["faturamento_real"][a] for a in anos]),
        "ipca_acumulado": m["ipca_acumulado"],
        "taxas": m["taxas"],
        "historico": {k: {a: mi(v[a]) for a in anos} for k, v in m["mensal_historico"].items()},
        "projecao": {},
    }
    for k in ("vendas", "faturamento"):
        dados["projecao"][k] = {}
        for c in ("conservador", "base", "desafiador"):
            pm = m["projecao_mensal"][k][c]
            dados["projecao"][k][c] = {"liquido": mi(pm["liquido"]), "bruto": mi(pm["bruto"]),
                                       "devolucao": mi(pm["devolucao"])}
        dados["projecao"][k]["total"] = {c: round(m["projecao_anual"][k][c] / MI, 2)
                                         for c in ("conservador", "base", "desafiador")}
    return dados


def main():
    m = json.loads(MODELO.read_text(encoding="utf-8"))
    dados = preparar(m)
    t = m["taxas"]
    html = (TEMPLATE.replace("__DATA__", json.dumps(dados, ensure_ascii=False))
            .replace("__TAXA_CON__", f"{t['conservador'] * 100:.2f}".replace(".", ","))
            .replace("__TAXA_BASE__", f"{t['base'] * 100:.2f}".replace(".", ","))
            .replace("__TAXA_DES__", f"{t['desafiador'] * 100:.2f}".replace(".", ",")))
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(html, encoding="utf-8")
    print("Dashboard gerado em", SAIDA)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vendas e faturamento 2022 a 2027 (dados fictícios)</title>
<meta name="description" content="Dashboard de vendas, faturamento e devoluções de uma indústria cerâmica fictícia, de 2022 a 2026, com correção pelo IPCA e projeção de 2027 em três cenários.">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
:root{--bg:#f5f7fa;--card:#ffffff;--ink:#16202c;--mute:#5b6878;--grid:#e3e8ef;--line:#d7dee8;--v:#1d5c7c;--f:#c8642b;--d:#a33b3b;--ok:#2e7d4f;color-scheme:light}
:root[data-theme="dark"]{--bg:#0f151d;--card:#17202b;--ink:#e8edf3;--mute:#9aa8b8;--grid:#263242;--line:#2a3646;--v:#7fc4e6;--f:#f0a277;--d:#e58f8f;--ok:#7fd1a2;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Segoe UI",system-ui,-apple-system,sans-serif;font-size:16px;line-height:1.45}
main{max-width:1180px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.6rem;margin:0}
.sub{color:var(--mute);margin:4px 0 16px}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:16px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .l{color:var(--mute);font-size:.88rem}
.kpi .v{font-size:1.55rem;font-weight:700;font-variant-numeric:tabular-nums;margin-top:2px}
.kpi .s{color:var(--mute);font-size:.85rem}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 16px 12px;min-width:0}
.card.full{grid-column:1/-1}
.card h2{font-size:1.05rem;margin:0 0 2px}
.hint{color:var(--mute);font-size:.88rem;margin:0 0 10px}
.chart{position:relative;height:300px}
.tog{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;margin:4px 0 10px}
.tog button{background:transparent;color:var(--ink);border:0;padding:7px 14px;font:inherit;cursor:pointer}
.tog button[aria-pressed="true"]{background:var(--ink);color:var(--bg)}
.ipca{margin:8px 0 0;font-weight:600;color:var(--ok)}
.note{color:var(--mute);font-size:.86rem;margin-top:14px}
@media (max-width:820px){.grid{grid-template-columns:1fr}.chart{height:260px}}
</style>
</head>
<body>
<main>
  <div class="top">
    <div>
      <h1>Vendas e faturamento, 2022 a 2026, com projeção para 2027</h1>
      <p class="sub">Indústria cerâmica fictícia · valores em R$ milhões · dezembro de 2026 fechado</p>
    </div>
    <div class="tog"><button id="theme" type="button" aria-pressed="true">Modo claro</button></div>
  </div>

  <section class="kpis" aria-label="Indicadores principais">
    <div class="kpi"><div class="l">Vendas 2026</div><div class="v" id="k1"></div><div class="s" id="k1s"></div></div>
    <div class="kpi"><div class="l">Faturamento 2026</div><div class="v" id="k2"></div><div class="s" id="k2s"></div></div>
    <div class="kpi"><div class="l">Vendas 2027, cenário base</div><div class="v" id="k3"></div><div class="s" id="k3s"></div></div>
    <div class="kpi"><div class="l">Faturamento 2027, cenário base</div><div class="v" id="k4"></div><div class="s" id="k4s"></div></div>
  </section>

  <div class="grid">
    <section class="card" aria-labelledby="t1">
      <h2 id="t1">1. Vendas, faturamento e devoluções por ano</h2>
      <p class="hint">Valores nominais. Devoluções em vermelho, em escala própria.</p>
      <div class="chart"><canvas id="c1" role="img" aria-label="Barras anuais de vendas, faturamento e devoluções de 2022 a 2026"></canvas></div>
    </section>

    <section class="card" aria-labelledby="t2">
      <h2 id="t2">2. Faturamento corrigido pelo IPCA</h2>
      <p class="hint">Preços de dezembro de 2026. Cada ano usa o IPCA acumulado até 2026.</p>
      <div class="chart"><canvas id="c2" role="img" aria-label="Barras do faturamento de cada ano em preços de dezembro de 2026"></canvas></div>
      <p class="ipca" id="ipcaInfo"></p>
    </section>

    <section class="card full" aria-labelledby="t3">
      <h2 id="t3">3. Vendas e faturamento por mês, 2022 a 2026</h2>
      <p class="hint">Uma linha por ano, com 2026 em destaque. A faixa sombreada mostra o mínimo e o máximo de 2022 a 2025 em cada mês.</p>
      <div class="tog" role="group" aria-label="Escolher métrica do histórico mensal">
        <button id="hv" aria-pressed="true">Vendas</button>
        <button id="hf" aria-pressed="false">Faturamento</button>
      </div>
      <div class="chart" style="height:340px"><canvas id="c3" role="img" aria-label="Linhas mensais de vendas ou faturamento por ano, de 2022 a 2026"></canvas></div>
    </section>

    <section class="card full" aria-labelledby="t4">
      <h2 id="t4">4. Projeção mensal de 2027</h2>
      <p class="hint">Barras: cenário base mês a mês. Linhas: conservador e desafiador. Tracejado: devoluções do cenário base. Valores líquidos de devoluções, exceto na aba Devoluções.</p>
      <div class="tog" role="group" aria-label="Escolher métrica da projeção">
        <button id="pv" aria-pressed="true">Vendas</button>
        <button id="pf" aria-pressed="false">Faturamento</button>
        <button id="pd" aria-pressed="false">Devoluções</button>
      </div>
      <div class="chart" style="height:340px"><canvas id="c4" role="img" aria-label="Barras e linhas mensais da projeção de 2027 nos três cenários"></canvas></div>
    </section>
  </div>

  <p class="note">
    Dados fictícios. Taxa de devolução = devoluções ÷ vendas de cada ano. Conservador usa a maior taxa anual (__TAXA_CON__%),
    base a média ponderada de 2022 a 2026 (__TAXA_BASE__%) e desafiador a menor (__TAXA_DES__%). A projeção anual usa a média
    de dois métodos: tendência linear e crescimento composto. O IPCA de 2026 é uma premissa ilustrativa.
  </p>
</main>

<script>
const D = __DATA__;
const PASTEL = ['#9fb3cf', '#a9cba3', '#dcc08f', '#c4a6cc'];
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmt = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
let c1, c2, c3, c4, metricaHist = 'vendas', metricaProj = 'vendas';

function opcoes(extra) {
  const ink = css('--mute'), grid = css('--grid');
  return Object.assign({responsive: true, maintainAspectRatio: false,
    plugins: {legend: {labels: {color: css('--ink')}}, tooltip: {callbacks: {label: c => c.dataset.label + ': R$ ' + fmt(c.parsed.y) + ' mi'}}},
    scales: {x: {ticks: {color: ink}, grid: {color: grid}}, y: {ticks: {color: ink, callback: v => fmt(v)}, grid: {color: grid}, beginAtZero: true}}}, extra || {});
}

function fator() { return D.faturamento_real.map((r, i) => r); }

function graficoAnual() {
  c1 = new Chart(document.getElementById('c1'), {type: 'bar', data: {labels: D.anos, datasets: [
    {label: 'Vendas', data: D.vendas, backgroundColor: rgba(css('--v'), 0.55), borderColor: css('--v'), borderWidth: 1.5},
    {label: 'Faturamento', data: D.faturamento, backgroundColor: rgba(css('--f'), 0.55), borderColor: css('--f'), borderWidth: 1.5},
    {label: 'Devoluções', data: D.devolucoes, backgroundColor: rgba(css('--d'), 0.7), borderColor: css('--d'), borderWidth: 1.5}
  ]}, options: opcoes()});
  c2 = new Chart(document.getElementById('c2'), {type: 'bar', data: {labels: D.anos, datasets: [
    {label: 'Faturamento corrigido', data: D.faturamento_real, backgroundColor: rgba(css('--f'), 0.55), borderColor: css('--f'), borderWidth: 1.5}
  ]}, options: opcoes({plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => 'R$ ' + fmt(c.parsed.y) + ' mi'}}}})});
}

function graficoHistorico() {
  const serie = D.historico[metricaHist];
  const hist = ['2022', '2023', '2024', '2025'];
  const cor = css(metricaHist === 'vendas' ? '--v' : '--f');
  const mn = D.meses.map((_, i) => Math.min(...hist.map(a => serie[a][i])));
  const mx = D.meses.map((_, i) => Math.max(...hist.map(a => serie[a][i])));
  const ds = [
    {label: 'mín 2022–2025', _oculto: true, data: mn, borderWidth: 0, pointRadius: 0, fill: false},
    {label: 'Faixa 2022–2025', data: mx, borderWidth: 0, pointRadius: 0, fill: '-1', backgroundColor: rgba(cor, 0.13)},
    ...hist.map((a, i) => ({label: a, data: serie[a], borderColor: PASTEL[i], backgroundColor: PASTEL[i], borderWidth: 2.5, pointRadius: 3, tension: 0.3})),
    {label: '2026', data: serie['2026'], borderColor: cor, backgroundColor: cor, borderWidth: 4, pointRadius: 5, tension: 0.3}
  ];
  if (c3) c3.destroy();
  c3 = new Chart(document.getElementById('c3'), {type: 'line', data: {labels: D.meses, datasets: ds},
    options: opcoes({interaction: {mode: 'index', intersect: false},
      plugins: {legend: {labels: {color: css('--ink'), filter: item => !ds[item.datasetIndex]._oculto}},
        tooltip: {filter: i => !i.dataset._oculto, callbacks: {label: c => c.dataset.label + ': R$ ' + fmt(c.parsed.y) + ' mi'}}}})});
}

function graficoProjecao() {
  const p = D.projecao[metricaProj === 'devolucoes' ? 'vendas' : metricaProj];
  const cor = css(metricaProj === 'faturamento' ? '--f' : '--v');
  const devolucoes = metricaProj === 'devolucoes';
  const ds = devolucoes ? [
    {label: 'Devoluções, conservador', type: 'line', data: p.conservador.devolucao, borderColor: css('--mute'), borderWidth: 2, pointRadius: 2, tension: 0.25},
    {label: 'Devoluções, base', type: 'bar', data: p.base.devolucao, backgroundColor: rgba(css('--d'), 0.55), borderColor: css('--d'), borderWidth: 1},
    {label: 'Devoluções, desafiador', type: 'line', data: p.desafiador.devolucao, borderColor: css('--ok'), borderWidth: 2, pointRadius: 2, tension: 0.25}
  ] : [
    {label: 'Base (barras)', type: 'bar', data: p.base.liquido, backgroundColor: rgba(cor, 0.4), borderColor: cor, borderWidth: 1},
    {label: 'Conservador', data: p.conservador.liquido, borderColor: css('--mute'), backgroundColor: css('--mute'), borderWidth: 2, tension: 0.25, pointRadius: 2},
    {label: 'Base', data: p.base.liquido, borderColor: cor, backgroundColor: cor, borderWidth: 3, tension: 0.25, pointRadius: 3},
    {label: 'Desafiador', data: p.desafiador.liquido, borderColor: css('--ok'), backgroundColor: css('--ok'), borderWidth: 2, tension: 0.25, pointRadius: 2},
    {label: 'Devoluções (base)', data: p.base.devolucao, borderColor: css('--d'), backgroundColor: css('--d'), borderWidth: 2, borderDash: [6, 4], tension: 0.25, pointRadius: 0}
  ];
  if (c4) c4.destroy();
  c4 = new Chart(document.getElementById('c4'), {type: 'bar', data: {labels: D.meses, datasets: ds}, options: opcoes()});
}

function marcar(ids, ativo) {
  ids.forEach(([id, valor]) => document.getElementById(id).setAttribute('aria-pressed', valor === ativo ? 'true' : 'false'));
}

function kpis() {
  const t = D.projecao.vendas.total, f = D.projecao.faturamento.total;
  const n = D.anos.length - 1;
  document.getElementById('k1').textContent = 'R$ ' + fmt(D.vendas[n]) + ' mi';
  document.getElementById('k1s').textContent = 'Em 2025: R$ ' + fmt(D.vendas[n - 1]) + ' mi';
  document.getElementById('k2').textContent = 'R$ ' + fmt(D.faturamento[n]) + ' mi';
  document.getElementById('k2s').textContent = 'Em 2025: R$ ' + fmt(D.faturamento[n - 1]) + ' mi';
  const liqV = D.projecao.vendas.base.liquido.reduce((a, b) => a + b, 0);
  const liqF = D.projecao.faturamento.base.liquido.reduce((a, b) => a + b, 0);
  document.getElementById('k3').textContent = 'R$ ' + fmt(t.base) + ' mi';
  document.getElementById('k3s').textContent = 'Líquido de devoluções: R$ ' + fmt(liqV) + ' mi';
  document.getElementById('k4').textContent = 'R$ ' + fmt(f.base) + ' mi';
  document.getElementById('k4s').textContent = 'Líquido de devoluções: R$ ' + fmt(liqF) + ' mi';
}

function textoIpca() {
  const n = D.anos.length - 1;
  const nominal = D.faturamento[n] / D.faturamento[0] - 1;
  const real = D.faturamento_real[n] / D.faturamento_real[0] - 1;
  const pct = x => Math.round(x * 100) + '%';
  document.getElementById('ipcaInfo').textContent =
    'Faturamento real cresceu ' + pct(real) + ' de 2022 a 2026 (nominal +' + pct(nominal) +
    ', IPCA acumulado +' + pct(D.ipca_acumulado) + ').';
}

function desenhar() {
  [c1, c2, c3, c4].forEach(c => c && c.destroy());
  graficoAnual(); graficoHistorico(); graficoProjecao();
}

document.getElementById('hv').addEventListener('click', () => { metricaHist = 'vendas'; marcar([['hv','vendas'],['hf','faturamento']], 'vendas'); graficoHistorico(); });
document.getElementById('hf').addEventListener('click', () => { metricaHist = 'faturamento'; marcar([['hv','vendas'],['hf','faturamento']], 'faturamento'); graficoHistorico(); });
document.getElementById('pv').addEventListener('click', () => { metricaProj = 'vendas'; marcar([['pv','vendas'],['pf','faturamento'],['pd','devolucoes']], 'vendas'); graficoProjecao(); });
document.getElementById('pf').addEventListener('click', () => { metricaProj = 'faturamento'; marcar([['pv','vendas'],['pf','faturamento'],['pd','devolucoes']], 'faturamento'); graficoProjecao(); });
document.getElementById('pd').addEventListener('click', () => { metricaProj = 'devolucoes'; marcar([['pv','vendas'],['pf','faturamento'],['pd','devolucoes']], 'devolucoes'); graficoProjecao(); });
document.getElementById('theme').addEventListener('click', () => {
  const escuro = document.documentElement.getAttribute('data-theme') === 'dark';
  document.documentElement.setAttribute('data-theme', escuro ? 'light' : 'dark');
  const b = document.getElementById('theme');
  b.textContent = escuro ? 'Modo escuro' : 'Modo claro';
  b.setAttribute('aria-pressed', escuro ? 'false' : 'true');
  desenhar();
});

kpis(); textoIpca(); desenhar();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
