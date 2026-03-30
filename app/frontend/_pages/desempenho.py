"""
Página: Desempenho Estratégico
Scorecard, Pareto, RevPAR, sazonalidade, alertas e simulador de cenário.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import TEMA
from app.backend.data_service import recalcular_scorecard
from app.frontend.charts import (
    fig_pareto,
    fig_revpar,
    fig_sazonalidade,
    fig_scorecard,
)

T = TEMA

# Limiares de alerta
_LIMIAR_OCUP_CRITICO  = 60.0   # abaixo = vermelho
_LIMIAR_OCUP_BOM      = 75.0   # acima  = verde
_LIMIAR_AVAL_CRITICO  = 3.8    # abaixo = vermelho
_LIMIAR_AVAL_BOM      = 4.3    # acima  = verde


def _badge(valor: float, limiar_crit: float, limiar_bom: float, fmt: str) -> str:
    """Retorna HTML com cor de alerta."""
    txt = fmt.format(valor)
    if valor < limiar_crit:
        cor, icone = T["red"],   "⚠️"
    elif valor >= limiar_bom:
        cor, icone = T["green"], "✓"
    else:
        cor, icone = T["muted"], ""
    return f"<span style='color:{cor}'>{icone} {txt}</span>"


def render(agg: dict, kpis: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>🎯 Desempenho Estratégico</h3>",
        unsafe_allow_html=True,
    )

    scorecard    = agg["scorecard"]
    pareto       = agg["pareto"]
    sazon_idx    = agg["sazon_idx"]
    por_cidade_e = agg["por_cidade_ext"]

    if scorecard.empty:
        st.info("Nenhum dado disponível com os filtros aplicados.")
        return

    # ── KPIs adicionais ───────────────────────────────────────────────────
    receita_total   = kpis["receita_raw"]
    top3_pct        = pareto["Receita_Pct"].head(3).sum() if not pareto.empty else 0
    rev_por_cliente = por_cidade_e["RevPorCliente"].mean() if not por_cidade_e.empty else 0
    revpar_medio    = por_cidade_e["RevPAR"].mean() if not por_cidade_e.empty else 0
    score_lider     = scorecard["Score"].iloc[0] if not scorecard.empty else 0

    ka, kb, kc, kd = st.columns(4)
    extra_kpis = [
        (ka, f"Top 3 Cidades",               f"{top3_pct:.0f}% receita",   T["accent"], "Concentração"),
        (kb, f"R$ {rev_por_cliente/1e3:.1f}k", "Receita / Cliente",        T["green"],  "Ticket Médio"),
        (kc, f"R$ {revpar_medio/1e3:.1f}k",    "RevPAR Proxy",             T["amber"],  "Eficiência"),
        (kd, f"{score_lider:.0f}/100",          f"Score · {scorecard['Cidade'].iloc[0]}", T["gold"], "Líder"),
    ]
    for col, val, lbl, cor, sub in extra_kpis:
        col.markdown(
            f"<div class='metric-card'>"
            f"<p class='metric-sub'>{sub}</p>"
            f"<p class='metric-value' style='color:{cor}'>{val}</p>"
            f"<p class='metric-label'>{lbl}</p>"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Pesos configuráveis do scorecard ──────────────────────────────────
    with st.expander("⚙️ Ajustar pesos do Score", expanded=False):
        st.markdown(
            f"<p style='color:{T['muted']};font-size:11px;margin:0 0 8px 0'>"
            "Os pesos devem somar 100%. O score é recalculado em tempo real.</p>",
            unsafe_allow_html=True,
        )
        pw1, pw2, pw3, pw4 = st.columns(4)
        w_rec  = pw1.slider("Receita (%)",    0, 100, 40, 5)
        w_ocu  = pw2.slider("Ocupação (%)",   0, 100, 30, 5)
        w_ava  = pw3.slider("Avaliação (%)",  0, 100, 20, 5)
        w_cli  = pw4.slider("Clientes (%)",   0, 100, 10, 5)
        soma   = w_rec + w_ocu + w_ava + w_cli
        if soma != 100:
            st.warning(f"Os pesos somam {soma}% — ajuste para totalizar 100%.")
        else:
            scorecard = recalcular_scorecard(
                agg["por_cidade"],
                w_receita=w_rec/100, w_ocupacao=w_ocu/100,
                w_avaliacao=w_ava/100, w_clientes=w_cli/100,
            )

    # ── Scorecard ─────────────────────────────────────────────────────────
    st.plotly_chart(fig_scorecard(scorecard), use_container_width=True)

    # ── Sazonalidade + Pareto ─────────────────────────────────────────────
    ca, cb = st.columns([0.50, 0.50])
    ca.plotly_chart(fig_sazonalidade(sazon_idx), use_container_width=True)
    cb.plotly_chart(fig_pareto(pareto),          use_container_width=True)

    # ── RevPAR ────────────────────────────────────────────────────────────
    st.plotly_chart(fig_revpar(por_cidade_e), use_container_width=True)

    # ── Tabela comparativa com alertas ────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['accent']};font-size:13px;font-weight:700;margin:8px 0 2px 0'>"
        "📊 Tabela Comparativa de Cidades</p>"
        f"<p style='color:{T['muted']};font-size:11px;margin:0 0 8px 0'>"
        f"<span style='color:{T['red']}'>⚠️ Vermelho</span>: Ocup. &lt; {_LIMIAR_OCUP_CRITICO:.0f}% "
        f"ou Aval. &lt; {_LIMIAR_AVAL_CRITICO} &nbsp;|&nbsp; "
        f"<span style='color:{T['green']}'>✓ Verde</span>: Ocup. ≥ {_LIMIAR_OCUP_BOM:.0f}% "
        f"ou Aval. ≥ {_LIMIAR_AVAL_BOM}</p>",
        unsafe_allow_html=True,
    )

    linhas_html = []
    for _, r in scorecard.iterrows():
        ocup_html = _badge(r["Ocupacao"],  _LIMIAR_OCUP_CRITICO,  _LIMIAR_OCUP_BOM,  "{:.1f}%")
        aval_html = _badge(r["Avaliacao"], _LIMIAR_AVAL_CRITICO,  _LIMIAR_AVAL_BOM,  "{:.2f}")
        score_cor = T["accent"] if r["Score"] >= 70 else (T["gold"] if r["Score"] >= 50 else T["muted"])
        linhas_html.append(
            f"<tr>"
            f"<td style='text-align:center'>{int(r['Rank'])}</td>"
            f"<td><b>{r['Cidade']}</b></td>"
            f"<td style='text-align:center'>{r['Estado']}</td>"
            f"<td style='text-align:right'>R$ {r['Receita']/1e6:.2f}M</td>"
            f"<td style='text-align:center'>{ocup_html}</td>"
            f"<td style='text-align:center'>{aval_html}</td>"
            f"<td style='text-align:right'>{int(r['Clientes']):,}".replace(",", ".") +
            f"</td>"
            f"<td style='text-align:center;color:{score_cor};font-weight:700'>{r['Score']:.1f}</td>"
            f"</tr>"
        )

    tabela_html = f"""
    <table style='width:100%;border-collapse:collapse;font-size:12px;color:{T["text"]}'>
      <thead>
        <tr style='background:{T["bg2"]};color:{T["accent"]};font-weight:700'>
          <th style='padding:6px 4px;text-align:center'>#</th>
          <th style='padding:6px 8px;text-align:left'>Cidade</th>
          <th style='padding:6px 4px;text-align:center'>UF</th>
          <th style='padding:6px 8px;text-align:right'>Receita Total</th>
          <th style='padding:6px 8px;text-align:center'>Ocup. Média</th>
          <th style='padding:6px 8px;text-align:center'>Avaliação</th>
          <th style='padding:6px 8px;text-align:right'>Clientes</th>
          <th style='padding:6px 8px;text-align:center'>Score</th>
        </tr>
      </thead>
      <tbody>
        {"".join(f"<tr style='background:{'rgba(255,255,255,0.03)' if i%2==0 else 'transparent'}'>{row[4:]}" for i, row in enumerate(linhas_html))}
      </tbody>
    </table>
    """
    # Reconstrói sem o workaround acima - mais limpo
    rows_body = ""
    for i, row in enumerate(linhas_html):
        bg = f"background:{T['bg2']}" if i % 2 == 0 else ""
        rows_body += f"<tr style='{bg}'>{row[4:]}"  # remove o <tr> original

    tabela_html = f"""
    <div style='overflow-x:auto'>
    <table style='width:100%;border-collapse:collapse;font-size:12px;color:{T["text"]}'>
      <thead>
        <tr style='background:{T["bg2"]};color:{T["accent"]};font-weight:700'>
          <th style='padding:7px 4px;text-align:center'>#</th>
          <th style='padding:7px 8px;text-align:left'>Cidade</th>
          <th style='padding:7px 4px;text-align:center'>UF</th>
          <th style='padding:7px 8px;text-align:right'>Receita Total</th>
          <th style='padding:7px 8px;text-align:center'>Ocup. Média</th>
          <th style='padding:7px 8px;text-align:center'>Avaliação</th>
          <th style='padding:7px 8px;text-align:right'>Clientes</th>
          <th style='padding:7px 8px;text-align:center'>Score</th>
        </tr>
      </thead>
      <tbody>
        {"".join(linhas_html)}
      </tbody>
    </table>
    </div>
    """
    st.markdown(tabela_html, unsafe_allow_html=True)

    # ── Simulador de cenário ──────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"<p style='color:{T['accent']};font-size:13px;font-weight:700;margin:0 0 6px 0'>"
        "🔮 Simulador de Cenário</p>"
        f"<p style='color:{T['muted']};font-size:11px;margin:0 0 10px 0'>"
        "Simule o impacto de melhorias operacionais sobre a receita total.</p>",
        unsafe_allow_html=True,
    )

    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        delta_ocup = st.slider(
            "Melhora na ocupação (p.p.)",
            min_value=0, max_value=20, value=0, step=1,
            help="Quantos pontos percentuais a ocupação média aumentaria.",
        )
    with sc2:
        delta_preco = st.slider(
            "Aumento de preço médio (%)",
            min_value=0, max_value=30, value=0, step=1,
            help="Percentual de aumento no ticket médio por cliente.",
        )
    with sc3:
        delta_aval = st.slider(
            "Melhora na avaliação (pts)",
            min_value=0.0, max_value=1.0, value=0.0, step=0.1,
            format="%.1f",
            help="Impacto estimado: cada +0.1 na avaliação média gera +2% de clientes.",
        )

    # Cálculo do impacto
    ocup_atual      = kpis["ocupacao_raw"]
    receita_atual   = kpis["receita_raw"]
    clientes_atual  = agg["mensal"]["Clientes"].sum() if not agg["mensal"].empty else 1

    fator_ocup   = (ocup_atual + delta_ocup) / ocup_atual if ocup_atual > 0 else 1.0
    fator_preco  = 1 + delta_preco / 100
    fator_aval   = 1 + (delta_aval / 0.1) * 0.02   # +2% clientes por +0.1 pt avaliação
    fator_total  = fator_ocup * fator_preco * fator_aval

    receita_sim  = receita_atual * fator_total
    delta_receita = receita_sim - receita_atual
    delta_pct    = (fator_total - 1) * 100

    r1, r2, r3, r4 = st.columns(4)
    metricas_sim = [
        (r1, kpis["receita"],                    "Receita Atual",    T["muted"]),
        (r2, f"R$ {receita_sim/1e6:.1f}M",       "Receita Simulada", T["accent"]),
        (r3, f"+R$ {delta_receita/1e6:.1f}M",    "Ganho Estimado",   T["green"] if delta_receita >= 0 else T["red"]),
        (r4, f"+{delta_pct:.1f}%",               "Variação Total",   T["green"] if delta_pct >= 0 else T["red"]),
    ]
    for col, val, lbl, cor in metricas_sim:
        col.markdown(
            f"<div class='metric-card' style='margin-top:4px'>"
            f"<p class='metric-value' style='color:{cor};font-size:22px'>{val}</p>"
            f"<p class='metric-label'>{lbl}</p>"
            f"</div>",
            unsafe_allow_html=True,
        )

    if delta_pct > 0:
        cor_green = T["green"]
        cor_muted = T["muted"]
        st.markdown(
            f"<p style='color:{cor_muted};font-size:11px;margin-top:8px'>"
            f"💡 Com ocupação +{delta_ocup}p.p., preço +{delta_preco}% e avaliação +{delta_aval:.1f}pt, "
            f"a receita cresceria <b style='color:{cor_green}'>{delta_pct:.1f}%</b>, "
            f"gerando <b style='color:{cor_green}'>R$ {delta_receita/1e6:.1f}M</b> adicionais.</p>",
            unsafe_allow_html=True,
        )
