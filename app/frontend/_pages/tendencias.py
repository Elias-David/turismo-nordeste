"""
Página: Tendências
Evolução temporal por estado, avaliação mensal e distribuição de clientes.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import TEMA
from app.frontend.charts import (
    fig_aval_mensal,
    fig_clientes_estado,
    fig_clientes_tipo,
    fig_tend_estado_ocupacao,
    fig_tend_estado_receita,
)

T = TEMA


def render(agg: dict, kpis: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>📉 Tendências</h3>",
        unsafe_allow_html=True,
    )

    tend_estado    = agg["tend_estado"]
    aval_mensal    = agg["aval_mensal"]
    clientes_tipo  = agg["clientes_tipo"]
    clientes_estado = agg["clientes_estado"]
    por_tipo       = agg["por_tipo"]

    if tend_estado.empty:
        st.info("Nenhum dado disponível com os filtros aplicados.")
        return

    tipos = list(por_tipo["Tipo de Empreendimento"].unique())

    # ── Seção 1: Evolução por Estado ──────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:4px 0 8px 0'>"
        "Como cada estado evoluiu ao longo do ano?</p>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    c1.plotly_chart(fig_tend_estado_receita(tend_estado), use_container_width=True)
    c2.plotly_chart(fig_tend_estado_ocupacao(tend_estado), use_container_width=True)

    st.markdown(
        f"<p style='color:{T['muted']};font-size:11px;margin:-8px 0 16px 0'>"
        "Cada linha representa um estado. Compare sazonalidade, picos e quedas entre regiões.</p>",
        unsafe_allow_html=True,
    )

    # ── Seção 2: Qualidade ao longo do tempo ──────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:4px 0 8px 0'>"
        "A satisfação dos hóspedes está melhorando ou piorando?</p>",
        unsafe_allow_html=True,
    )

    ca, cb = st.columns([0.55, 0.45])
    ca.plotly_chart(fig_aval_mensal(aval_mensal), use_container_width=True)

    # Mini tabela: melhor e pior mês de avaliação
    if not aval_mensal.empty:
        melhor = aval_mensal.loc[aval_mensal["Avaliacao"].idxmax()]
        pior   = aval_mensal.loc[aval_mensal["Avaliacao"].idxmin()]
        variacao = aval_mensal["Avaliacao"].max() - aval_mensal["Avaliacao"].min()

        cb.markdown(
            f"<div style='background:{T['card']};border:1px solid {T['grid']};"
            f"border-radius:10px;padding:16px 20px;margin-top:12px'>"
            f"<p style='color:{T['muted']};font-size:10px;font-weight:700;"
            f"letter-spacing:0.8px;text-transform:uppercase;margin:0 0 12px 0'>"
            f"Avaliação — Destaques</p>"

            f"<p style='color:{T['muted']};font-size:11px;margin:0 0 2px 0'>Melhor mês</p>"
            f"<p style='color:{T['green']};font-size:20px;font-weight:900;margin:0 0 8px 0'>"
            f"{melhor['Mes_PT']} · {melhor['Avaliacao']:.2f}/5</p>"

            f"<p style='color:{T['muted']};font-size:11px;margin:0 0 2px 0'>Pior mês</p>"
            f"<p style='color:{T['red']};font-size:20px;font-weight:900;margin:0 0 8px 0'>"
            f"{pior['Mes_PT']} · {pior['Avaliacao']:.2f}/5</p>"

            f"<p style='color:{T['muted']};font-size:11px;margin:0 0 2px 0'>Amplitude anual</p>"
            f"<p style='color:{T['text']};font-size:18px;font-weight:700;margin:0'>"
            f"{variacao:.2f} pontos</p>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # ── Seção 3: Demanda de clientes ──────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:16px 0 8px 0'>"
        "De onde vêm os clientes e qual tipo de empreendimento atrai mais?</p>",
        unsafe_allow_html=True,
    )

    cd, ce = st.columns(2)
    cd.plotly_chart(fig_clientes_estado(clientes_estado), use_container_width=True)
    ce.plotly_chart(fig_clientes_tipo(clientes_tipo, tipos), use_container_width=True)

    st.markdown(
        f"<p style='color:{T['muted']};font-size:11px;margin:-8px 0 0 0'>"
        "Volume total de clientes por estado (esq.) e evolução mensal por tipo de empreendimento (dir.).</p>",
        unsafe_allow_html=True,
    )
