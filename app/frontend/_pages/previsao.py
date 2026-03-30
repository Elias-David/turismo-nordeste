"""
Página: Previsão
Projeção simplificada para o gestor — linguagem de negócio, sem jargão técnico.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.backend.config import TEMA
from app.backend.forecast_service import (
    forecast_holt_winters,
    forecast_sarima,
    forecast_seasonal_naive,
    run_forecasts,
)
from app.frontend.charts import fig_forecast, fig_forecast_compare

T = TEMA


def _fmt_receita(v: float) -> str:
    if v >= 1e6:
        return f"R$ {v/1e6:.1f}M"
    return f"R$ {v/1e3:.0f}k"


def _fmt_ocup(v: float) -> str:
    return f"{v:.1f}%"


def _fmt_cli(v: float) -> str:
    return f"{int(v):,}".replace(",", ".")


def render(agg: dict, kpis: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>📈 Projeção</h3>",
        unsafe_allow_html=True,
    )

    mensal = agg["mensal"]

    if mensal.empty or len(mensal) < 4:
        st.info("Dados insuficientes para projeção com os filtros aplicados.")
        return

    # ── Controle único: horizonte ─────────────────────────────────────────
    col_ctrl, col_esp = st.columns([0.35, 0.65])
    with col_ctrl:
        horizonte = st.select_slider(
            "Quantos meses à frente?",
            options=[3, 6, 12],
            value=6,
            format_func=lambda v: f"Próximos {v} meses",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Calcula previsões (Holt-Winters, melhor método disponível) ────────
    with st.spinner("Calculando projeção…"):
        resultados = run_forecasts(mensal, horizonte=horizonte, metodo="Holt-Winters")

    if not resultados:
        st.warning("Não foi possível calcular a projeção. Tente ajustar os filtros.")
        return

    # ── Cards de resumo executivo ─────────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:0 0 8px 0'>"
        f"Expectativa para os próximos {horizonte} meses</p>",
        unsafe_allow_html=True,
    )

    escala_map  = {"Receita (R$)": 1e6, "Ocupação (%)": 1.0, "Clientes": 1.0}
    fmt_map     = {"Receita (R$)": _fmt_receita, "Ocupação (%)": _fmt_ocup, "Clientes": _fmt_cli}
    label_map   = {"Receita (R$)": "Receita esperada", "Ocupação (%)": "Ocupação esperada", "Clientes": "Clientes esperados"}
    icon_map    = {"Receita (R$)": "💰", "Ocupação (%)": "🏨", "Clientes": "👥"}

    cols_card = st.columns(len(resultados))
    for col, (chave, res) in zip(cols_card, resultados.items()):
        fmt = fmt_map[res.metrica]
        esc = escala_map[res.metrica]
        lbl = label_map[res.metrica]
        icon = icon_map[res.metrica]

        # Intervalo do período inteiro
        total_min = res.ic_baixo_80.sum()
        total_max = res.ic_alto_80.sum()
        total_ponto = res.previsao.sum()

        # Variação vs histórico equivalente
        hist_periodo = res.historico.iloc[-horizonte:].sum() if len(res.historico) >= horizonte else res.historico.sum()
        if hist_periodo != 0:
            var_pct = (total_ponto - hist_periodo) / hist_periodo * 100
            var_cor = T["green"] if var_pct >= 0 else T["red"]
            sinal   = "▲" if var_pct >= 0 else "▼"
            var_html = (
                f"<p style='color:{var_cor};font-size:11px;margin:4px 0 0 0'>"
                f"{sinal} {abs(var_pct):.1f}% vs período anterior</p>"
            )
        else:
            var_html = ""

        cor_accent = T["accent"]
        col.markdown(
            f"<div class='metric-card'>"
            f"<p class='metric-sub'>{icon} {lbl}</p>"
            f"<p class='metric-value' style='color:{cor_accent}'>{fmt(total_ponto)}</p>"
            f"<p class='metric-label'>Intervalo provável: {fmt(total_min)} – {fmt(total_max)}</p>"
            f"{var_html}"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Gráficos (linguagem visual, sem jargão) ────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:0 0 8px 0'>"
        "Evolução projetada mês a mês</p>",
        unsafe_allow_html=True,
    )

    chaves = list(resultados.keys())
    if len(chaves) == 3:
        c1, c2, c3 = st.columns(3)
        for col, chave in zip([c1, c2, c3], chaves):
            col.plotly_chart(fig_forecast(resultados[chave]), use_container_width=True)
    else:
        for chave in chaves:
            st.plotly_chart(fig_forecast(resultados[chave]), use_container_width=True)

    # ── Tabela mês a mês em português claro ──────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:12px 0 8px 0'>"
        "Projeção detalhada mês a mês</p>",
        unsafe_allow_html=True,
    )

    tabela_rows = []
    periodos = list(resultados[chaves[0]].previsao.index)
    for i, periodo in enumerate(periodos):
        row = {"Mês": periodo}
        for chave, res in resultados.items():
            fmt = fmt_map[res.metrica]
            esc = escala_map[res.metrica]
            ponto = res.previsao.iloc[i]
            lo    = res.ic_baixo_80.iloc[i]
            hi    = res.ic_alto_80.iloc[i]
            row[label_map[res.metrica]] = fmt(ponto)
            row[f"Intervalo {icon_map[res.metrica]}"] = f"{fmt(lo)} – {fmt(hi)}"
        tabela_rows.append(row)

    st.dataframe(pd.DataFrame(tabela_rows), use_container_width=True, hide_index=True)

    # ── Aviso simples, sem jargão ─────────────────────────────────────────
    st.markdown(
        f"<div style='background:{T['bg2']};border:1px solid {T['grid']};"
        f"border-radius:8px;padding:10px 16px;margin-top:12px'>"
        f"<p style='color:{T['muted']};font-size:11px;margin:0'>"
        f"⚠️ <b>Como interpretar:</b> os valores mostrados são estimativas baseadas no padrão "
        f"histórico dos últimos meses. A faixa de intervalo indica o cenário pessimista e otimista. "
        f"Use como referência para planejamento, não como garantia. "
        f"Quanto mais dados históricos disponíveis, mais precisa a projeção."
        f"</p></div>",
        unsafe_allow_html=True,
    )

    # ── Comparação de métodos (para quem quiser aprofundar) ───────────────
    with st.expander("🔬 Comparar modelos de projeção (análise técnica)"):
        metrica_sel = st.selectbox(
            "Métrica",
            options=list(resultados.keys()),
            format_func=lambda k: resultados[k].metrica,
            key="metrica_comp",
        )
        serie = resultados[metrica_sel].historico

        with st.spinner("Calculando…"):
            fn_map = {
                "Holt-Winters":   forecast_holt_winters,
                "SARIMA":         forecast_sarima,
                "Seasonal Naïve": forecast_seasonal_naive,
            }
            todos = {}
            for nome, fn in fn_map.items():
                try:
                    todos[nome] = fn(serie, serie.name, horizonte)
                except Exception:
                    pass

        if todos:
            st.plotly_chart(fig_forecast_compare(todos), use_container_width=True)

            esc = escala_map.get(resultados[metrica_sel].metrica, 1.0)
            fmt = fmt_map.get(resultados[metrica_sel].metrica, str)
            rows_comp = {}
            for nome, res in todos.items():
                rows_comp[res.metodo] = {
                    idx: fmt(v) for idx, v in res.previsao.items()
                }
            st.dataframe(pd.DataFrame(rows_comp), use_container_width=True)
