"""
Funções de construção dos gráficos Plotly.
Cada função recebe apenas os dados necessários e retorna um go.Figure pronto.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from app.backend.config import CORES_ESTADO, CORES_TIPO, ESTADO_NOME, MES_PT, TEMA

T = TEMA

# ─── Constantes de estilo ─────────────────────────────────────────────────
_LW_PRIMARY   = 2.5   # linha principal
_LW_SECONDARY = 1.5   # linha secundária / referência
_LW_THIN      = 1.0   # linha de grade / divisor
_MARKER_SM    = 6
_MARKER_MD    = 8
_OPACITY_BAR  = 0.90
_OPACITY_FILL = 0.10


# ─── Helpers ──────────────────────────────────────────────────────────────
def _base_layout(
    title: str,
    height: int = 300,
    margin: dict | None = None,
) -> dict:
    """Layout base compartilhado por todos os gráficos."""
    return dict(
        title=dict(
            text=title,
            font=dict(color=T["text"], size=13, family="Inter, Arial, sans-serif"),
            x=0, xanchor="left", pad=dict(l=4),
        ),
        paper_bgcolor=T["bg2"],
        plot_bgcolor=T["bg2"],
        font=dict(color=T["text"], family="Inter, Arial, sans-serif"),
        height=height,
        margin=margin or dict(t=44, b=32, l=52, r=24),
    )


def _axis(title: str = "", rng: list | None = None, size: int = 10) -> dict:
    d = dict(
        gridcolor=T["grid"], gridwidth=0.5,
        linecolor=T["grid"], showline=True,
        tickfont=dict(color=T["muted"], size=size),
        title_text=title,
        title_font=dict(color=T["muted"], size=11),
        showgrid=True, zeroline=False,
    )
    if rng:
        d["range"] = rng
    return d


def _legend(**kwargs) -> dict:
    return dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(size=11, color=T["text"]),
        **kwargs,
    )


# ─── Gráfico 1: Receita mensal por tipo ───────────────────────────────────
def fig_receita_tipo(sazon: pd.DataFrame, tipos: list[str]) -> go.Figure:
    fig = go.Figure()
    for tipo in tipos:
        sub = sazon[sazon["Tipo de Empreendimento"] == tipo].copy()
        if sub.empty:
            continue
        cor = CORES_TIPO[tipo]
        fig.add_trace(go.Scatter(
            x=sub["Mes_PT"], y=sub["Receita"] / 1e6,
            name=tipo, mode="lines+markers",
            line=dict(color=cor, width=_LW_PRIMARY),
            marker=dict(size=_MARKER_SM, color=cor,
                        line=dict(width=1, color=T["bg2"])),
            hovertemplate=f"<b>{tipo}</b> | %{{x}}<br>R$ %{{y:.2f}}M<extra></extra>",
        ))
        if len(sub) >= 3:
            mm3 = sub["Receita"].rolling(3, min_periods=1).mean() / 1e6
            fig.add_trace(go.Scatter(
                x=sub["Mes_PT"], y=mm3,
                name=f"{tipo} MM3",
                mode="lines",
                line=dict(color=cor, width=_LW_THIN, dash="dot"),
                opacity=0.45,
                showlegend=False,
                hoverinfo="skip",
            ))
    fig.update_layout(
        **_base_layout("Receita Mensal por Tipo  ·  R$ M  (pontilhado = média móvel 3m)"),
        legend=_legend(),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("R$ M"))
    return fig


# ─── Gráfico 2: Donut receita por tipo ────────────────────────────────────
def fig_donut_tipo(por_tipo: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=por_tipo["Tipo de Empreendimento"],
        values=por_tipo["Receita"],
        marker=dict(
            colors=[CORES_TIPO.get(t, "#888") for t in por_tipo["Tipo de Empreendimento"]],
            line=dict(color=T["bg2"], width=2),
        ),
        hole=0.52,
        textinfo="label+percent",
        textfont=dict(color=T["text"], size=11),
        hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f}<br>%{percent}<extra></extra>",
        pull=[0.04] * len(por_tipo),
    ))
    fig.update_layout(
        **_base_layout("Share de Receita por Tipo", margin=dict(t=44, b=32, l=12, r=12)),
        showlegend=False,
    )
    return fig


# ─── Gráfico 3: Receita por estado ────────────────────────────────────────
def fig_receita_estado(por_estado: pd.DataFrame) -> go.Figure:
    ymax = por_estado["Receita"].max() / 1e6 * 1.28
    fig = go.Figure(go.Bar(
        x=por_estado["Estado_Nome"],
        y=por_estado["Receita"] / 1e6,
        marker=dict(
            color=[CORES_ESTADO.get(e, "#888") for e in por_estado["Estado"]],
            opacity=_OPACITY_BAR,
            line=dict(width=0),
        ),
        text=[f"R${v:.1f}M" for v in por_estado["Receita"] / 1e6],
        textposition="outside",
        textfont=dict(color=T["text"], size=10),
        hovertemplate="<b>%{x}</b><br>R$ %{y:.2f}M<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Receita Acumulada por Estado"))
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("R$ M", [0, ymax]))
    return fig


# ─── Gráfico 4: Ocupação mensal ───────────────────────────────────────────
def fig_ocupacao(mensal: pd.DataFrame, ocupacao_media: float) -> go.Figure:
    cores = [T["green"] if v >= ocupacao_media else T["red"] for v in mensal["Ocupacao"]]
    fig = go.Figure(go.Bar(
        x=mensal["Mes_PT"], y=mensal["Ocupacao"],
        marker=dict(color=cores, opacity=_OPACITY_BAR, line=dict(width=0)),
        text=[f"{v:.1f}%" for v in mensal["Ocupacao"]],
        textposition="outside",
        textfont=dict(color=T["muted"], size=9),
        hovertemplate="<b>%{x}</b><br>Ocupação: %{y:.1f}%<extra></extra>",
    ))
    fig.add_shape(
        type="line", x0=-0.5, x1=len(mensal) - 0.5,
        y0=ocupacao_media, y1=ocupacao_media,
        line=dict(color=T["amber"], width=_LW_SECONDARY, dash="dash"),
    )
    fig.add_annotation(
        x=len(mensal) - 1.5, y=ocupacao_media + 1.5,
        text=f"Média {ocupacao_media:.1f}%",
        showarrow=False, font=dict(color=T["amber"], size=10),
    )
    fig.update_layout(**_base_layout("Taxa de Ocupação Mensal  (%)"))
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("%", [mensal["Ocupacao"].min() - 5, mensal["Ocupacao"].max() + 10]))
    return fig


# ─── Gráfico 5: Volume de clientes ────────────────────────────────────────
def fig_clientes(mensal: pd.DataFrame) -> go.Figure:
    mom = mensal["Clientes"].pct_change() * 100
    hover_texts = []
    for i, (cli, m) in enumerate(zip(mensal["Clientes"], mom)):
        if i == 0 or pd.isna(m):
            hover_texts.append(f"Clientes: {cli:,.0f}".replace(",", "."))
        else:
            sinal = "▲" if m >= 0 else "▼"
            hover_texts.append(
                f"Clientes: {cli:,.0f}<br>{sinal} {abs(m):.1f}% vs mês anterior".replace(",", ".")
            )

    fig = go.Figure(go.Scatter(
        x=mensal["Mes_PT"], y=mensal["Clientes"],
        mode="lines+markers", fill="tozeroy",
        fillcolor=f"rgba(78,154,241,{_OPACITY_FILL})",
        line=dict(color=T["accent"], width=_LW_PRIMARY),
        marker=dict(size=_MARKER_SM, color=T["accent"],
                    line=dict(width=1, color=T["bg2"])),
        text=hover_texts,
        hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>",
    ))
    fig.update_layout(
        **_base_layout("Volume de Clientes por Mês",
                       margin=dict(t=44, b=32, l=62, r=24)),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("Clientes"))
    return fig


# ─── Gráfico 6: Ranking avaliação por cidade ──────────────────────────────
def fig_avaliacao_cidade(aval_rank: pd.DataFrame) -> go.Figure:
    aval_max = aval_rank["Avaliacao"].max()
    aval_min = aval_rank["Avaliacao"].min()
    labels = [
        f"{v:.2f}{'  ★' if v == aval_max else ('  !' if v == aval_min else '')}"
        for v in aval_rank["Avaliacao"]
    ]
    cores = [
        T["green"] if v == aval_max else (T["red"] if v == aval_min else CORES_ESTADO.get(e, "#888"))
        for v, e in zip(aval_rank["Avaliacao"], aval_rank["Estado"])
    ]
    fig = go.Figure(go.Bar(
        x=aval_rank["Avaliacao"],
        y=aval_rank["Cidade"],
        orientation="h",
        marker=dict(color=cores, opacity=_OPACITY_BAR, line=dict(width=0)),
        text=labels,
        textposition="outside",
        textfont=dict(color=T["muted"], size=9),
        hovertemplate="<b>%{y}</b><br>Avaliação: %{x:.2f}/5<extra></extra>",
    ))
    fig.update_layout(
        **_base_layout("Ranking de Avaliação por Cidade",
                       margin=dict(t=44, b=32, l=124, r=52)),
    )
    fig.update_xaxes(_axis("Avaliação (1–5)",
                           [aval_rank["Avaliacao"].min() - 0.1,
                            aval_rank["Avaliacao"].max() + 0.3]))
    fig.update_yaxes(_axis(size=9))
    return fig


# ─── Gráfico 7: Heatmap receita cidade × mês ──────────────────────────────
_TEXT_POS: dict[str, str] = {
    "Fortaleza": "top right", "Natal": "top right",
    "Recife": "bottom right", "Teresina": "bottom left",
    "Canoa Quebrada": "top left", "Jericoacoara": "top left",
    "Pipa": "bottom right", "Genipabu": "top right",
    "Porto de Galinhas": "bottom left", "Olinda": "bottom right",
    "Luis Correia": "top center", "Parnaiba": "bottom center",
}


def fig_heatmap(heat: pd.DataFrame, top_n: int = 8) -> go.Figure:
    if heat.empty:
        return go.Figure()
    if len(heat) > top_n:
        heat = heat.loc[heat.sum(axis=1).nlargest(top_n).index]
    n_cidades = len(heat)
    altura = max(280, 64 + n_cidades * 30)
    heat_vals = heat.values / 1e3
    titulo = (
        f"Mapa de Calor · Top {n_cidades} Cidades × Mês  (R$ mil)"
        if n_cidades < 12 else
        "Mapa de Calor · Receita por Cidade × Mês  (R$ mil)"
    )
    # Escala quente: azul-escuro → âmbar → laranja-avermelhado
    colorscale = [
        [0.00, "#152040"],
        [0.25, "#1e4080"],
        [0.50, "#2e6fc4"],
        [0.72, "#f4a340"],
        [1.00, "#e05c5c"],
    ]
    fig = go.Figure(go.Heatmap(
        z=heat_vals,
        x=[MES_PT.get(str(m), str(m)) for m in heat.columns],
        y=heat.index.tolist(),
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(
            title=dict(text="R$ mil", font=dict(color=T["muted"], size=10)),
            tickfont=dict(color=T["muted"], size=9),
            thickness=12,
        ),
        hovertemplate="<b>%{y}</b><br>%{x}: R$ %{z:.0f} mil<extra></extra>",
        xgap=2, ygap=2,
    ))
    fig.update_layout(
        **_base_layout(titulo, height=altura,
                       margin=dict(t=48, b=32, l=134, r=84)),
    )
    fig.update_xaxes(tickfont=dict(color=T["muted"]))
    fig.update_yaxes(tickfont=dict(color=T["text"], size=10))
    return fig


# ─── Gráfico 8: Scatter ocupação × receita ────────────────────────────────
def fig_scatter(por_cidade: pd.DataFrame) -> go.Figure:
    if por_cidade.empty:
        return go.Figure()

    ocup_med = por_cidade["Ocupacao"].mean()
    rec_med  = (por_cidade["Receita"] / 1e6).mean()
    ocup_min = por_cidade["Ocupacao"].min() - 2
    ocup_max = por_cidade["Ocupacao"].max() + 2
    rec_min  = por_cidade["Receita"].min() / 1e6 - 0.5
    rec_max  = por_cidade["Receita"].max() / 1e6 + 0.5

    fig = go.Figure()

    # Quadrantes — opacidade aumentada para visibilidade
    quadrantes = [
        (ocup_med, ocup_max, rec_med, rec_max,  "rgba(52,211,153,0.08)"),   # verde: boa ocup + boa rec
        (ocup_min, ocup_med, rec_med, rec_max,  "rgba(244,163,64,0.07)"),   # âmbar: baixa ocup + boa rec
        (ocup_med, ocup_max, rec_min, rec_med,  "rgba(244,163,64,0.07)"),   # âmbar: boa ocup + baixa rec
        (ocup_min, ocup_med, rec_min, rec_med,  "rgba(248,113,113,0.08)"),  # vermelho: ruim nos dois
    ]
    for x0, x1, y0, y1, cor in quadrantes:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1,
                      fillcolor=cor, line=dict(width=0), layer="below")

    # Linhas de média
    for axis, val, label in [
        ("x", ocup_med, f"Ocup. média {ocup_med:.1f}%"),
        ("y", rec_med,  f"Rec. média R${rec_med:.1f}M"),
    ]:
        kw = dict(x0=val, x1=val, y0=rec_min, y1=rec_max) if axis == "x" else \
             dict(x0=ocup_min, x1=ocup_max, y0=val, y1=val)
        fig.add_shape(type="line", **kw,
                      line=dict(color=T["grid"], width=_LW_THIN, dash="dash"))
        ann_kw = dict(x=val, y=rec_max * 0.97, xanchor="left") if axis == "x" else \
                 dict(x=ocup_max * 0.98, y=val, yanchor="bottom", xanchor="right")
        fig.add_annotation(**ann_kw, text=label, showarrow=False,
                           font=dict(color=T["muted"], size=8))

    for estado in sorted(por_cidade["Estado"].unique()):
        sub = por_cidade[por_cidade["Estado"] == estado]
        fig.add_trace(go.Scatter(
            x=sub["Ocupacao"], y=sub["Receita"] / 1e6,
            mode="markers+text",
            name=ESTADO_NOME.get(estado, estado),
            text=sub["Cidade"],
            textposition=[_TEXT_POS.get(c, "top center") for c in sub["Cidade"]],
            textfont=dict(size=8, color=T["text"]),
            marker=dict(
                size=sub["Avaliacao"] * 4.5,
                color=CORES_ESTADO.get(estado, "#888"),
                opacity=0.88,
                line=dict(width=1.5, color=T["bg2"]),
            ),
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Ocupação: %{x:.1f}%<br>"
                "Receita: R$ %{y:.1f}M<extra></extra>"
            ),
        ))
    fig.update_layout(
        **_base_layout(
            "Ocupação vs Receita  ·  tamanho = avaliação  ·  quadrantes = oportunidade",
            height=360,
            margin=dict(t=50, b=42, l=60, r=24),
        ),
        legend=_legend(),
    )
    fig.update_xaxes(_axis("Ocupação (%)"))
    fig.update_yaxes(_axis("Receita (R$ M)"))
    return fig


# ─── Gráfico 9: Avaliação por estado e tipo ───────────────────────────────
def fig_avaliacao_estado_tipo(aval_tipo: pd.DataFrame, tipos: list[str]) -> go.Figure:
    fig = go.Figure()
    for tipo in tipos:
        sub = aval_tipo[aval_tipo["Tipo de Empreendimento"] == tipo].sort_values("Estado_Nome")
        if sub.empty:
            continue
        fig.add_trace(go.Bar(
            y=sub["Estado_Nome"], x=sub["Avaliacao Media (1-5)"],
            orientation="h",
            name=tipo,
            marker=dict(color=CORES_TIPO[tipo], opacity=_OPACITY_BAR, line=dict(width=0)),
            text=[f"{v:.2f}" for v in sub["Avaliacao Media (1-5)"]],
            textposition="outside",
            textfont=dict(color=T["muted"], size=9),
            hovertemplate=f"<b>{tipo}</b> – %{{y}}<br>Avaliação: %{{x:.2f}}<extra></extra>",
        ))
    fig.update_layout(
        **_base_layout(
            "Avaliação Média por Estado e Tipo",
            height=320,
            margin=dict(t=48, b=42, l=104, r=64),
        ),
        barmode="group",
        legend=_legend(),
    )
    fig.update_xaxes(_axis("Avaliação (1–5)", [3.2, 5.0]))
    fig.update_yaxes(_axis())
    return fig


# ─── Gráfico 10: Scorecard ranking de cidades ─────────────────────────────
def fig_scorecard(scorecard: pd.DataFrame) -> go.Figure:
    if scorecard.empty:
        return go.Figure()

    top = scorecard.head(12)
    # Gradiente de cor baseado no score: verde (alto) → âmbar (médio) → vermelho (baixo)
    def _score_color(s):
        if s >= 70:
            return T["green"]
        if s >= 50:
            return T["amber"]
        return T["red"]

    cores = [_score_color(s) for s in top["Score"]]

    fig = go.Figure(go.Bar(
        x=top["Score"],
        y=top["Cidade"],
        orientation="h",
        marker=dict(color=cores, opacity=_OPACITY_BAR, line=dict(width=0)),
        text=[f"{v:.1f}" for v in top["Score"]],
        textposition="outside",
        textfont=dict(color=T["muted"], size=9),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Score: %{x:.1f}/100<extra></extra>"
        ),
    ))
    fig.update_layout(
        **_base_layout(
            "Score Composto por Cidade  ·  Receita 40% · Ocupação 30% · Avaliação 20% · Clientes 10%",
            height=360,
            margin=dict(t=50, b=32, l=144, r=64),
        ),
    )
    fig.update_xaxes(_axis("Score (0–100)", [0, top["Score"].max() * 1.18]))
    fig.update_yaxes(_axis(size=9))
    return fig


# ─── Gráfico 11: Índice de sazonalidade ───────────────────────────────────
def fig_sazonalidade(sazon_idx: pd.DataFrame) -> go.Figure:
    if sazon_idx.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=sazon_idx["Mes_PT"],
        y=sazon_idx["Indice_Receita"],
        name="Receita",
        marker=dict(
            color=[T["accent"] if v >= 100 else T["muted"] for v in sazon_idx["Indice_Receita"]],
            opacity=_OPACITY_BAR,
            line=dict(width=0),
        ),
        hovertemplate="<b>%{x}</b><br>Índice Receita: %{y:.1f}  (100 = média anual)<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=sazon_idx["Mes_PT"],
        y=sazon_idx["Indice_Ocupacao"],
        name="Ocupação",
        mode="lines+markers",
        line=dict(color=T["amber"], width=_LW_SECONDARY),
        marker=dict(size=_MARKER_SM, color=T["amber"],
                    line=dict(width=1, color=T["bg2"])),
        hovertemplate="<b>%{x}</b><br>Índice Ocupação: %{y:.1f}<extra></extra>",
    ))
    fig.add_shape(
        type="line", x0=-0.5, x1=len(sazon_idx) - 0.5,
        y0=100, y1=100,
        line=dict(color=T["muted"], width=_LW_THIN, dash="dash"),
    )
    fig.add_annotation(
        x=len(sazon_idx) - 1, y=103,
        text="Média = 100", showarrow=False,
        font=dict(color=T["muted"], size=9),
    )
    fig.update_layout(
        **_base_layout(
            "Índice de Sazonalidade  ·  100 = média anual",
            height=300,
            margin=dict(t=48, b=32, l=52, r=24),
        ),
        legend=_legend(),
        barmode="overlay",
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("Índice"))
    return fig


# ─── Gráfico 12: Pareto de receita por cidade ─────────────────────────────
def fig_pareto(pareto: pd.DataFrame) -> go.Figure:
    if pareto.empty:
        return go.Figure()

    cores = [CORES_ESTADO.get(e, "#888") for e in pareto["Estado"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=pareto["Cidade"],
        y=pareto["Receita_Pct"],
        name="% Receita",
        marker=dict(color=cores, opacity=_OPACITY_BAR, line=dict(width=0)),
        hovertemplate="<b>%{x}</b><br>Participação: %{y:.1f}%<extra></extra>",
        yaxis="y",
    ))
    fig.add_trace(go.Scatter(
        x=pareto["Cidade"],
        y=pareto["Receita_Acum"],
        name="% Acumulado",
        mode="lines+markers",
        line=dict(color=T["amber"], width=_LW_SECONDARY),
        marker=dict(size=_MARKER_SM, color=T["amber"],
                    line=dict(width=1, color=T["bg2"])),
        hovertemplate="<b>%{x}</b><br>Acumulado: %{y:.1f}%<extra></extra>",
        yaxis="y2",
    ))
    fig.add_shape(
        type="line", x0=-0.5, x1=len(pareto) - 0.5,
        y0=80, y1=80, yref="y2",
        line=dict(color=T["red"], width=_LW_THIN, dash="dash"),
    )
    fig.add_annotation(
        x=len(pareto) - 1, y=82, yref="y2",
        text="80%", showarrow=False,
        font=dict(color=T["red"], size=9),
    )
    fig.update_layout(
        **_base_layout(
            "Concentração de Receita por Cidade  ·  Análise de Pareto",
            height=320,
            margin=dict(t=48, b=52, l=52, r=64),
        ),
        legend=_legend(),
        yaxis=dict(
            title_text="% Receita",
            title_font=dict(color=T["muted"], size=11),
            tickfont=dict(color=T["muted"], size=10),
            gridcolor=T["grid"], gridwidth=0.5, showgrid=True,
        ),
        yaxis2=dict(
            title_text="% Acumulado",
            title_font=dict(color=T["muted"], size=11),
            tickfont=dict(color=T["muted"], size=10),
            overlaying="y", side="right",
            range=[0, 108], showgrid=False,
        ),
    )
    fig.update_xaxes(tickfont=dict(color=T["muted"], size=9))
    return fig


# ─── Gráfico 13: RevPAR proxy por cidade ──────────────────────────────────
def fig_revpar(por_cidade_ext: pd.DataFrame) -> go.Figure:
    if por_cidade_ext.empty:
        return go.Figure()

    df = por_cidade_ext.sort_values("RevPAR", ascending=True)
    revpar_medio = df["RevPAR"].mean()

    cores = [T["accent"] if v >= revpar_medio else T["muted"] for v in df["RevPAR"]]

    fig = go.Figure(go.Bar(
        x=df["RevPAR"] / 1e3,
        y=df["Cidade"],
        orientation="h",
        marker=dict(color=cores, opacity=_OPACITY_BAR, line=dict(width=0)),
        text=[f"R${v/1e3:.1f}k" for v in df["RevPAR"]],
        textposition="outside",
        textfont=dict(color=T["muted"], size=9),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "RevPAR proxy: R$ %{x:.1f}k / pt. ocupação<extra></extra>"
        ),
    ))
    fig.add_shape(
        type="line",
        x0=revpar_medio / 1e3, x1=revpar_medio / 1e3,
        y0=-0.5, y1=len(df) - 0.5,
        line=dict(color=T["amber"], width=_LW_SECONDARY, dash="dash"),
    )
    fig.add_annotation(
        x=revpar_medio / 1e3, y=len(df) - 0.8,
        text=f"Média {revpar_medio/1e3:.1f}k",
        showarrow=False, font=dict(color=T["amber"], size=9),
        xanchor="left",
    )
    fig.update_layout(
        **_base_layout(
            "RevPAR Proxy  ·  Receita por Ponto de Ocupação  (R$ mil)",
            height=360,
            margin=dict(t=48, b=32, l=144, r=72),
        ),
    )
    fig.update_xaxes(_axis("R$ mil / pt. ocup."))
    fig.update_yaxes(_axis(size=9))
    return fig


# ─── Gráfico 16: Receita mensal por estado (tendência) ───────────────────
def fig_tend_estado_receita(tend_estado: pd.DataFrame) -> go.Figure:
    if tend_estado.empty:
        return go.Figure()
    fig = go.Figure()
    for estado in sorted(tend_estado["Estado"].unique()):
        sub = tend_estado[tend_estado["Estado"] == estado]
        nome = sub["Estado_Nome"].iloc[0] if "Estado_Nome" in sub.columns else estado
        cor  = CORES_ESTADO.get(estado, "#888")
        fig.add_trace(go.Scatter(
            x=sub["Mes_PT"], y=sub["Receita"] / 1e6,
            name=nome, mode="lines+markers",
            line=dict(color=cor, width=_LW_PRIMARY),
            marker=dict(size=_MARKER_SM, color=cor,
                        line=dict(width=1, color=T["bg2"])),
            hovertemplate=f"<b>{nome}</b> | %{{x}}<br>R$ %{{y:.2f}}M<extra></extra>",
        ))
    fig.update_layout(
        **_base_layout("Receita Mensal por Estado  ·  R$ M", height=300),
        legend=_legend(),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("R$ M"))
    return fig


# ─── Gráfico 17: Ocupação mensal por estado ───────────────────────────────
def fig_tend_estado_ocupacao(tend_estado: pd.DataFrame) -> go.Figure:
    if tend_estado.empty:
        return go.Figure()
    fig = go.Figure()
    for estado in sorted(tend_estado["Estado"].unique()):
        sub = tend_estado[tend_estado["Estado"] == estado]
        nome = sub["Estado_Nome"].iloc[0] if "Estado_Nome" in sub.columns else estado
        cor  = CORES_ESTADO.get(estado, "#888")
        fig.add_trace(go.Scatter(
            x=sub["Mes_PT"], y=sub["Ocupacao"],
            name=nome, mode="lines+markers",
            line=dict(color=cor, width=_LW_PRIMARY),
            marker=dict(size=_MARKER_SM, color=cor,
                        line=dict(width=1, color=T["bg2"])),
            hovertemplate=f"<b>{nome}</b> | %{{x}}<br>Ocupação: %{{y:.1f}}%<extra></extra>",
        ))
    fig.update_layout(
        **_base_layout("Taxa de Ocupação Mensal por Estado  ·  %", height=300),
        legend=_legend(),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("%"))
    return fig


# ─── Gráfico 18: Evolução da avaliação média mensal ──────────────────────
def fig_aval_mensal(aval_mensal: pd.DataFrame) -> go.Figure:
    if aval_mensal.empty:
        return go.Figure()
    media_geral = aval_mensal["Avaliacao"].mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=aval_mensal["Mes_PT"], y=aval_mensal["Avaliacao"],
        mode="lines+markers",
        line=dict(color=T["amber"], width=_LW_PRIMARY),
        marker=dict(
            size=_MARKER_MD,
            color=[T["green"] if v >= media_geral else T["red"] for v in aval_mensal["Avaliacao"]],
            line=dict(width=1.5, color=T["bg2"]),
        ),
        hovertemplate="<b>%{x}</b><br>Avaliação média: %{y:.2f}/5<extra></extra>",
        showlegend=False,
    ))
    fig.add_shape(
        type="line", x0=-0.5, x1=len(aval_mensal) - 0.5,
        y0=media_geral, y1=media_geral,
        line=dict(color=T["muted"], width=_LW_THIN, dash="dash"),
    )
    fig.add_annotation(
        x=len(aval_mensal) - 1.5, y=media_geral + 0.04,
        text=f"Média {media_geral:.2f}",
        showarrow=False, font=dict(color=T["muted"], size=9),
    )
    fig.update_layout(
        **_base_layout("Evolução da Avaliação Média  ·  nota de 1 a 5", height=260),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("Nota", [aval_mensal["Avaliacao"].min() - 0.2,
                                     aval_mensal["Avaliacao"].max() + 0.2]))
    return fig


# ─── Gráfico 19: Clientes mensais por tipo ────────────────────────────────
def fig_clientes_tipo(clientes_tipo: pd.DataFrame, tipos: list[str]) -> go.Figure:
    if clientes_tipo.empty:
        return go.Figure()
    fig = go.Figure()
    for tipo in tipos:
        sub = clientes_tipo[clientes_tipo["Tipo de Empreendimento"] == tipo]
        if sub.empty:
            continue
        cor = CORES_TIPO.get(tipo, "#888")
        fig.add_trace(go.Bar(
            x=sub["Mes_PT"], y=sub["Clientes"],
            name=tipo,
            marker=dict(color=cor, opacity=_OPACITY_BAR, line=dict(width=0)),
            hovertemplate=f"<b>{tipo}</b> | %{{x}}<br>Clientes: %{{y:,.0f}}<extra></extra>",
        ))
    fig.update_layout(
        **_base_layout("Clientes por Tipo de Empreendimento  ·  mensal", height=280),
        barmode="group",
        legend=_legend(),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("Clientes"))
    return fig


# ─── Gráfico 20: Clientes por estado (barras) ────────────────────────────
def fig_clientes_estado(clientes_estado: pd.DataFrame) -> go.Figure:
    if clientes_estado.empty:
        return go.Figure()
    ymax = clientes_estado["Clientes"].max() * 1.28
    fig = go.Figure(go.Bar(
        x=clientes_estado["Estado_Nome"],
        y=clientes_estado["Clientes"],
        marker=dict(
            color=[CORES_ESTADO.get(e, "#888") for e in clientes_estado["Estado"]],
            opacity=_OPACITY_BAR, line=dict(width=0),
        ),
        text=[f"{v:,}".replace(",", ".") for v in clientes_estado["Clientes"]],
        textposition="outside",
        textfont=dict(color=T["text"], size=10),
        hovertemplate="<b>%{x}</b><br>Clientes: %{y:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Total de Clientes por Estado", height=260))
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis("Clientes", [0, ymax]))
    return fig


# ─── Gráfico 14: Previsão com bandas de confiança ─────────────────────────
def fig_forecast(result) -> go.Figure:
    if result is None:
        return go.Figure()

    hist    = result.historico
    prev    = result.previsao
    ic80_lo = result.ic_baixo_80
    ic80_hi = result.ic_alto_80
    ic95_lo = result.ic_baixo_95
    ic95_hi = result.ic_alto_95

    metrica = result.metrica
    if "R$" in metrica:
        escala, unidade = 1e6, "R$ M"
    elif "%" in metrica:
        escala, unidade = 1.0, "%"
    else:
        escala, unidade = 1.0, ""

    x_hist = list(hist.index)
    x_prev = list(prev.index)
    x_conn = [x_hist[-1], x_prev[0]]
    y_conn = [hist.iloc[-1] / escala, prev.iloc[0] / escala]

    fig = go.Figure()

    # Banda 95% — cinza azulado muito suave
    fig.add_trace(go.Scatter(
        x=x_prev + x_prev[::-1],
        y=list(ic95_hi / escala) + list(ic95_lo / escala)[::-1],
        fill="toself",
        fillcolor="rgba(78,154,241,0.08)",
        line=dict(width=0),
        name="IC 95%",
        hoverinfo="skip",
    ))

    # Banda 80% — azul mais visível
    fig.add_trace(go.Scatter(
        x=x_prev + x_prev[::-1],
        y=list(ic80_hi / escala) + list(ic80_lo / escala)[::-1],
        fill="toself",
        fillcolor="rgba(78,154,241,0.20)",
        line=dict(width=0),
        name="IC 80%",
        hoverinfo="skip",
    ))

    # Histórico
    fig.add_trace(go.Scatter(
        x=x_hist, y=hist.values / escala,
        mode="lines+markers",
        name="Histórico",
        line=dict(color=T["accent"], width=_LW_PRIMARY),
        marker=dict(size=_MARKER_SM, color=T["accent"],
                    line=dict(width=1, color=T["bg2"])),
        hovertemplate=f"<b>%{{x}}</b><br>{metrica}: %{{y:.2f}} {unidade}<extra></extra>",
    ))

    # Linha de conexão
    fig.add_trace(go.Scatter(
        x=x_conn, y=y_conn,
        mode="lines",
        line=dict(color=T["accent"], width=_LW_THIN, dash="dot"),
        showlegend=False,
        hoverinfo="skip",
    ))

    # Previsão — âmbar para contrastar com o azul histórico
    fig.add_trace(go.Scatter(
        x=x_prev, y=prev.values / escala,
        mode="lines+markers",
        name=f"Previsão ({result.metodo})",
        line=dict(color=T["amber"], width=_LW_PRIMARY, dash="dash"),
        marker=dict(size=_MARKER_MD, color=T["amber"], symbol="diamond",
                    line=dict(width=1, color=T["bg2"])),
        hovertemplate=(
            f"<b>%{{x}}</b><br>"
            f"Prev.: %{{y:.2f}} {unidade}<extra></extra>"
        ),
    ))

    # Divisor histórico/futuro
    n_hist = len(x_hist)
    fig.add_shape(
        type="line",
        x0=n_hist - 0.5, x1=n_hist - 0.5, y0=0, y1=1,
        xref="x", yref="paper",
        line=dict(color=T["muted"], width=_LW_THIN, dash="dot"),
    )
    fig.add_annotation(
        x=n_hist - 0.5, y=0.97, xref="x", yref="paper",
        text=" Hoje", showarrow=False,
        font=dict(color=T["muted"], size=9),
        xanchor="left", yanchor="top",
    )

    titulo = f"Previsão  ·  {metrica}  ({result.metodo})"
    fig.update_layout(
        **_base_layout(titulo, height=320, margin=dict(t=50, b=32, l=60, r=24)),
        legend=_legend(orientation="h", y=-0.18),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis(unidade))
    return fig


# ─── Gráfico 15: Comparação de métodos de previsão ────────────────────────
def fig_forecast_compare(results: dict) -> go.Figure:
    if not results:
        return go.Figure()

    first   = next(iter(results.values()))
    metrica = first.metrica
    if "R$" in metrica:
        escala, unidade = 1e6, "R$ M"
    elif "%" in metrica:
        escala, unidade = 1.0, "%"
    else:
        escala, unidade = 1.0, ""

    cores_metodo = {
        "Holt-Winters":              T["amber"],
        "SARIMA(1,1,1)×(1,1,1)₁₂":  T["green"],
        "Seasonal Naïve (baseline)": T["muted"],
    }

    fig = go.Figure()

    hist = first.historico
    fig.add_trace(go.Scatter(
        x=list(hist.index), y=hist.values / escala,
        mode="lines+markers",
        name="Histórico",
        line=dict(color=T["accent"], width=_LW_PRIMARY),
        marker=dict(size=_MARKER_SM, color=T["accent"],
                    line=dict(width=1, color=T["bg2"])),
        hovertemplate=f"<b>%{{x}}</b><br>{metrica}: %{{y:.2f}} {unidade}<extra></extra>",
    ))

    for nome, res in results.items():
        cor = cores_metodo.get(res.metodo, "#888")
        x_prev = list(res.previsao.index)
        fig.add_trace(go.Scatter(
            x=x_prev, y=res.previsao.values / escala,
            mode="lines+markers",
            name=res.metodo,
            line=dict(color=cor, width=_LW_SECONDARY, dash="dash"),
            marker=dict(size=_MARKER_SM, symbol="diamond",
                        color=cor, line=dict(width=1, color=T["bg2"])),
            hovertemplate=f"<b>{res.metodo}</b> · %{{x}}<br>%{{y:.2f}} {unidade}<extra></extra>",
        ))

    n_hist = len(hist)
    fig.add_shape(
        type="line",
        x0=n_hist - 0.5, x1=n_hist - 0.5, y0=0, y1=1,
        xref="x", yref="paper",
        line=dict(color=T["muted"], width=_LW_THIN, dash="dot"),
    )
    fig.add_annotation(
        x=n_hist - 0.5, y=0.97, xref="x", yref="paper",
        text=" Hoje", showarrow=False,
        font=dict(color=T["muted"], size=9),
        xanchor="left", yanchor="top",
    )

    fig.update_layout(
        **_base_layout(f"Comparação de Métodos  ·  {metrica}", height=320,
                       margin=dict(t=50, b=52, l=60, r=24)),
        legend=_legend(orientation="h", y=-0.24),
    )
    fig.update_xaxes(_axis())
    fig.update_yaxes(_axis(unidade))
    return fig
