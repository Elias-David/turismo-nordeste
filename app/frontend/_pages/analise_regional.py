"""
Página: Análise Regional
Heatmap + Scatter + Avaliações.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import TEMA
from app.frontend.charts import (
    fig_avaliacao_cidade,
    fig_avaliacao_estado_tipo,
    fig_heatmap,
    fig_scatter,
)

T = TEMA


def render(agg: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>🗺️ Análise Regional</h3>",
        unsafe_allow_html=True,
    )

    # ── Heatmap full width ─────────────────────────────────────────────────
    st.plotly_chart(fig_heatmap(agg["heat"]), use_container_width=True)

    # ── Scatter + Avaliação por cidade ────────────────────────────────────
    ca, cb = st.columns([0.52, 0.48])
    ca.plotly_chart(fig_scatter(agg["por_cidade"]),         use_container_width=True)
    cb.plotly_chart(fig_avaliacao_cidade(agg["aval_rank"]), use_container_width=True)

    # ── Avaliação por estado e tipo ───────────────────────────────────────
    st.plotly_chart(
        fig_avaliacao_estado_tipo(agg["aval_tipo"], agg["tipos_sel"]),
        use_container_width=True,
    )
