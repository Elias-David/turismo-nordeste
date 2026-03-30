"""
Página: Visão Geral
KPIs + gráficos de receita, ocupação e clientes.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import TEMA
from app.frontend.charts import (
    fig_clientes,
    fig_donut_tipo,
    fig_ocupacao,
    fig_receita_estado,
    fig_receita_tipo,
)

T = TEMA


def _trend_badge(mensal, col: str, fmt_fn) -> str:
    """Retorna HTML com seta de tendência MoM."""
    if len(mensal) < 2:
        return ""
    ref = mensal[col].iloc[-2]
    if ref == 0:
        return ""
    delta = (mensal[col].iloc[-1] - ref) / ref * 100
    sinal = "▲" if delta >= 0 else "▼"
    cor   = T["green"] if delta >= 0 else T["red"]
    return f"<span style='color:{cor};font-size:11px'>{sinal} {abs(delta):.1f}%</span>"


def render(agg: dict, kpis: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>📊 Visão Geral</h3>",
        unsafe_allow_html=True,
    )

    mensal = agg["mensal"]

    # ── KPIs com indicador de tendência MoM ───────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, kpis["receita"],   "Receita Total Anual", T["accent"],  _trend_badge(mensal, "Receita",  str)),
        (c2, kpis["clientes"],  "Clientes Atendidos",  T["green"],   _trend_badge(mensal, "Clientes", str)),
        (c3, kpis["ocupacao"],  "Ocupação Média",       "#ffa502",    _trend_badge(mensal, "Ocupacao", str)),
        (c4, kpis["avaliacao"], "Avaliação Média",      T["gold"],    ""),
    ]
    for col, val, lbl, cor, trend in cards:
        col.markdown(
            f"<div class='metric-card'>"
            f"<p class='metric-value' style='color:{cor}'>{val}</p>"
            f"<p class='metric-label'>{lbl}</p>"
            + (f"<p style='font-size:11px;margin:4px 0 0 0'>{trend}</p>" if trend else "")
            + "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Linha 1: Receita tipo + Donut + Estado ────────────────────────────
    ca, cb, cc = st.columns([0.42, 0.28, 0.30])
    ca.plotly_chart(fig_receita_tipo(agg["sazon"], agg["tipos_sel"]), use_container_width=True)
    cb.plotly_chart(fig_donut_tipo(agg["por_tipo"]),                  use_container_width=True)
    cc.plotly_chart(fig_receita_estado(agg["por_estado"]),            use_container_width=True)

    # ── Linha 2: Ocupação + Clientes ──────────────────────────────────────
    cd, ce = st.columns([0.55, 0.45])
    cd.plotly_chart(fig_ocupacao(agg["mensal"], kpis["ocupacao_raw"]), use_container_width=True)
    ce.plotly_chart(fig_clientes(agg["mensal"]),                       use_container_width=True)
