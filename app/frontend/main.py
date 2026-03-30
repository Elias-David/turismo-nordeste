"""
Entrypoint do frontend Streamlit.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import ESTADO_NOME, MES_PT, TEMA
from app.backend.data_service import aggregate, apply_filters, load_data, load_uploaded
from app.backend.pdf_service import gerar_pdf
from app.frontend.config import LAYOUT, PAGE_ICON, PAGE_TITLE
from app.frontend._pages import analise_regional, desempenho, insights, overview, previsao, tendencias

T = TEMA

# ─── Configuração da página ───────────────────────────────────────────────
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT,
    initial_sidebar_state="expanded",
)

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;900&display=swap');

    * {{ font-family: 'Inter', Arial, sans-serif; }}

    [data-testid="stAppViewContainer"] {{ background-color: {T["bg"]}; }}
    [data-testid="stSidebar"]          {{ background-color: {T["bg2"]}; border-right: 1px solid {T["grid"]}; }}
    [data-testid="stHeader"]           {{ background-color: {T["bg"]}; border-bottom: 1px solid {T["grid"]}; }}
    h1, h2, h3 {{ color: {T["text"]} !important; letter-spacing: -0.3px; }}
    .stMarkdown p {{ color: {T["text"]}; }}

    /* ── Abas ── */
    div[data-testid="stTabs"] button {{
        color: {T["muted"]};
        font-size: 13px;
        font-weight: 500;
        letter-spacing: 0.2px;
    }}
    div[data-testid="stTabs"] button[aria-selected="true"] {{
        color: {T["accent"]};
        font-weight: 600;
    }}

    /* ── Metric cards ── */
    .metric-card {{
        background: {T["card"]};
        border: 1px solid {T["grid"]};
        border-radius: 12px;
        padding: 18px 20px 14px 20px;
        text-align: center;
        transition: border-color 0.2s;
    }}
    .metric-card:hover {{ border-color: {T["accent"]}44; }}
    .metric-sub  {{ font-size: 10px; color: {T["muted"]}; margin: 0 0 4px 0;
                    letter-spacing: 0.8px; text-transform: uppercase; font-weight: 600; }}
    .metric-value {{ font-size: 26px; font-weight: 900; margin: 0; letter-spacing: -0.5px; }}
    .metric-label {{ font-size: 11px; color: {T["muted"]}; margin: 5px 0 0 0; font-weight: 500; }}

    /* ── Divisor ── */
    hr {{ border-color: {T["grid"]} !important; opacity: 0.6; }}

    /* ── CSS de impressão ── */
    @media print {{
        [data-testid="stSidebar"],
        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        .stExpander,
        footer {{ display: none !important; }}
        [data-testid="stAppViewContainer"] {{
            background-color: #ffffff !important;
            color: #000000 !important;
        }}
        [data-testid="stMainBlockContainer"] {{
            padding: 0 !important;
            max-width: 100% !important;
        }}
        .metric-card {{
            background: #f4f6fb !important;
            border: 1px solid #d0d7e3 !important;
        }}
        .metric-value, .metric-label, .metric-sub, p, h1, h2, h3 {{
            color: #000000 !important;
        }}
        .js-plotly-plot {{ page-break-inside: avoid; }}
    }}
</style>
""", unsafe_allow_html=True)

# ─── Dados ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"## {PAGE_ICON} Dados")

    uploaded_file = st.file_uploader(
        "Substituir base de dados",
        type=["xlsx", "csv"],
        help="Envie um arquivo .xlsx ou .csv com as mesmas colunas da base padrão.",
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        try:
            file_bytes = uploaded_file.read()
            df_full, erros = load_uploaded(file_bytes, uploaded_file.name)
            if erros:
                st.error(
                    f"Coluna(s) ausente(s): **{', '.join(erros)}**\n\n"
                    "Usando base de dados padrão."
                )
                df_full = load_data()
                _fonte = "📂 Base padrão"
            else:
                _fonte = f"✅ {uploaded_file.name}"
        except Exception as e:
            st.error(f"Erro ao ler o arquivo: {e}\n\nUsando base padrão.")
            df_full = load_data()
            _fonte = "📂 Base padrão"
    else:
        df_full = load_data()
        _fonte = "📂 Base padrão"

    st.markdown(
        f"<p style='color:{T['muted']};font-size:10px;margin:2px 0 10px 0'>"
        f"Fonte: <b style='color:{T['accent']}'>{_fonte}</b></p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

# ─── Sidebar — Filtros ────────────────────────────────────────────────────
_todos_estados = sorted(df_full["Estado"].unique())
_todos_tipos   = sorted(df_full["Tipo de Empreendimento"].unique())
_todos_meses   = list(MES_PT.values())
_todas_cidades = sorted(df_full["Cidade"].unique())

with st.sidebar:
    st.markdown("### Filtros")

    estados_sel = st.multiselect(
        "Estado",
        options=_todos_estados,
        default=_todos_estados,
        format_func=lambda x: ESTADO_NOME.get(x, x),
    )

    tipos_sel = st.multiselect(
        "Tipo de Empreendimento",
        options=_todos_tipos,
        default=_todos_tipos,
    )

    meses_sel = st.multiselect(
        "Mês",
        options=_todos_meses,
        default=_todos_meses,
    )

    cidades_disp = sorted(
        df_full[df_full["Estado"].isin(estados_sel)]["Cidade"].unique()
    )
    # Remove cidades que não existem no estado selecionado
    cidades_default = [c for c in cidades_disp]
    cidades_sel = st.multiselect(
        "Cidade",
        options=cidades_disp,
        default=cidades_default,
    )

    # Botão de reset
    filtros_alterados = (
        set(estados_sel) != set(_todos_estados)
        or set(tipos_sel) != set(_todos_tipos)
        or set(meses_sel) != set(_todos_meses)
        or set(cidades_sel) != set(_todas_cidades)
    )
    if filtros_alterados:
        if st.button("↺ Resetar filtros", use_container_width=True):
            st.rerun()

    st.markdown("---")
    # Contagem dinâmica + badge de filtros ativos
    _n_registros = len(
        df_full[
            df_full["Estado"].isin(estados_sel)
            & df_full["Tipo de Empreendimento"].isin(tipos_sel)
            & df_full["Mes_PT"].isin(meses_sel)
            & df_full["Cidade"].isin(cidades_sel)
        ]
    )
    _n_cidades = len(cidades_sel)
    _pct = _n_registros / len(df_full) * 100
    _badge_cor = T["accent"] if _pct == 100 else T["gold"]
    st.markdown(
        f"<p style='color:{T['muted']};font-size:11px'>"
        f"<span style='color:{_badge_cor}'>{_n_registros} registros ({_pct:.0f}%)</span>"
        f" · {_n_cidades} cidades<br>CE · RN · PE · PI · 12 meses</p>",
        unsafe_allow_html=True,
    )

# ─── Filtrar & Agregar ────────────────────────────────────────────────────
df = apply_filters(df_full, estados_sel, tipos_sel, meses_sel, cidades_sel)

if df.empty:
    st.warning("Nenhum dado encontrado com os filtros selecionados.")
    st.stop()

agg = aggregate(df)
agg["tipos_sel"] = tipos_sel  # repassar para as páginas

receita_total   = df["Receita Mensal (R$)"].sum()
clientes_total  = df["Numero de Clientes"].sum()
ocupacao_media  = df["Taxa de Ocupacao (%)"].mean()
avaliacao_media = df["Avaliacao Media (1-5)"].mean()

kpis = {
    "receita":       f"R$ {receita_total/1e6:.1f}M",
    "clientes":      f"{clientes_total:,}".replace(",", "."),
    "ocupacao":      f"{ocupacao_media:.1f}%",
    "avaliacao":     f"★ {avaliacao_media:.2f}/5",
    "receita_raw":   receita_total,
    "ocupacao_raw":  ocupacao_media,
}

# ─── Cabeçalho ────────────────────────────────────────────────────────────
st.markdown(
    f"<h1 style='text-align:center;font-size:26px;margin-bottom:4px'>"
    f"{PAGE_ICON} DASHBOARD · TURISMO DO NORDESTE BRASILEIRO</h1>"
    f"<p style='text-align:center;color:{T['muted']};font-size:13px;margin-top:0'>"
    "Análise de Desempenho Anual · CE · RN · PE · PI</p>",
    unsafe_allow_html=True,
)
st.markdown("---")

# ─── Navegação por abas ───────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Visão Geral",
    "🗺️ Análise Regional",
    "🎯 Desempenho",
    "📉 Tendências",
    "📈 Projeção",
    "📋 Insights",
])

with tab1:
    overview.render(agg, kpis)

with tab2:
    analise_regional.render(agg)

with tab3:
    desempenho.render(agg, kpis)

with tab4:
    tendencias.render(agg, kpis)

with tab5:
    previsao.render(agg, kpis)

with tab6:
    insights.render(agg, kpis)

# ─── Exportação ───────────────────────────────────────────────────────────
with st.expander("⬇️ Exportar"):
    st.markdown(
        f"<p style='color:{T['muted']};font-size:11px;margin:0 0 8px 0'>"
        "Dados brutos e agregações prontos para uso externo.</p>",
        unsafe_allow_html=True,
    )

    # ── Linha 1: dados brutos + PDF ───────────────────────────────────────
    col_csv, col_pdf = st.columns(2)

    csv_bytes = df.to_csv(index=False).encode("utf-8")
    col_csv.download_button(
        label="📄 Dados Brutos (CSV)",
        data=csv_bytes,
        file_name="turismo_nordeste_filtrado.csv",
        mime="text/csv",
        use_container_width=True,
    )

    with col_pdf:
        if st.button("📑 Gerar Relatório PDF", use_container_width=True):
            with st.spinner("Gerando PDF…"):
                try:
                    pdf_bytes = gerar_pdf(kpis, agg)
                    st.download_button(
                        label="⬇️ Baixar PDF",
                        data=pdf_bytes,
                        file_name="relatorio_turismo_nordeste.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
                except Exception as e:
                    st.error(f"Erro ao gerar PDF: {e}")

    # ── Linha 2: agregações ───────────────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['muted']};font-size:11px;margin:8px 0 4px 0'>"
        "Tabelas agregadas:</p>",
        unsafe_allow_html=True,
    )
    ea, eb, ec, ed = st.columns(4)

    ea.download_button(
        label="🏙️ Por Cidade",
        data=agg["por_cidade"].to_csv(index=False).encode("utf-8"),
        file_name="agregado_por_cidade.csv",
        mime="text/csv",
        use_container_width=True,
    )
    eb.download_button(
        label="🗺️ Por Estado",
        data=agg["por_estado"].to_csv(index=False).encode("utf-8"),
        file_name="agregado_por_estado.csv",
        mime="text/csv",
        use_container_width=True,
    )
    ec.download_button(
        label="🏨 Por Tipo",
        data=agg["por_tipo"].to_csv(index=False).encode("utf-8"),
        file_name="agregado_por_tipo.csv",
        mime="text/csv",
        use_container_width=True,
    )
    ed.download_button(
        label="🏆 Scorecard",
        data=agg["scorecard"].to_csv(index=False).encode("utf-8"),
        file_name="scorecard_cidades.csv",
        mime="text/csv",
        use_container_width=True,
    )

# ─── Rodapé ───────────────────────────────────────────────────────────────
st.markdown(
    f"<br><p style='text-align:center;color:{T['muted']};font-size:11px'>"
    "Dashboard · Turismo do Nordeste · Python + Plotly + Streamlit</p>",
    unsafe_allow_html=True,
)
