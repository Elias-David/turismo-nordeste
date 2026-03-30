"""
Página: Insights
Painel de alertas prioritários + principais conclusões em linguagem de gestor.
"""

from __future__ import annotations

import streamlit as st

from app.backend.config import TEMA

T = TEMA

# Limiares de alerta
_OCUP_CRITICO  = 60.0   # abaixo → alerta vermelho
_OCUP_ATENCAO  = 70.0   # abaixo → alerta amarelo
_AVAL_CRITICO  = 3.8    # abaixo → alerta vermelho
_AVAL_ATENCAO  = 4.0    # abaixo → alerta amarelo


def _alerta(icon: str, titulo: str, descricao: str, cor: str, acao: str) -> str:
    return (
        f"<div style='background:{T['card']};border-left:4px solid {cor};"
        f"border-radius:8px;padding:12px 16px;margin-bottom:8px'>"
        f"<p style='color:{cor};font-size:12px;font-weight:700;margin:0 0 3px 0'>"
        f"{icon} {titulo}</p>"
        f"<p style='color:{T['text']};font-size:13px;margin:0 0 5px 0'>{descricao}</p>"
        f"<p style='color:{T['muted']};font-size:11px;margin:0'>👉 {acao}</p>"
        f"</div>"
    )


def _insight_card(titulo: str, texto: str, acao: str) -> str:
    return (
        f"<div style='background:{T['bg2']};border:1px solid {T['grid']};"
        f"border-radius:8px;padding:12px 16px;margin-bottom:10px'>"
        f"<p style='color:{T['accent']};font-size:12px;font-weight:700;margin:0 0 4px 0'>{titulo}</p>"
        f"<p style='color:{T['text']};font-size:13px;margin:0 0 6px 0'>{texto}</p>"
        f"<p style='color:{T['muted']};font-size:11px;margin:0;"
        f"border-top:1px solid {T['grid']};padding-top:6px'>"
        f"💡 <em>{acao}</em></p>"
        f"</div>"
    )


def render(agg: dict, kpis: dict) -> None:
    st.markdown(
        f"<h3 style='color:{T['accent']};margin-bottom:4px'>📋 Insights & Alertas</h3>",
        unsafe_allow_html=True,
    )

    por_cidade = agg["por_cidade"]
    por_estado = agg["por_estado"]
    mensal     = agg["mensal"]
    aval_rank  = agg["aval_rank"]
    por_tipo   = agg["por_tipo"]

    if por_cidade.empty or por_estado.empty or mensal.empty:
        st.info("Nenhum dado disponível com os filtros aplicados.")
        return

    # ── Cálculos base ─────────────────────────────────────────────────────
    top_cidade  = por_cidade.sort_values("Receita", ascending=False).iloc[0]
    top_estado  = por_estado.iloc[0]
    pior_aval   = aval_rank.iloc[0]
    best_aval   = aval_rank.iloc[-1]
    best_ocup   = mensal.loc[mensal["Ocupacao"].idxmax()]
    worst_ocup  = mensal.loc[mensal["Ocupacao"].idxmin()]
    best_cli    = mensal.loc[mensal["Clientes"].idxmax()]
    rec_tipo    = por_tipo.set_index("Tipo de Empreendimento")["Receita"].to_dict()
    dif_pct     = (
        (max(rec_tipo.values()) - min(rec_tipo.values())) / max(rec_tipo.values()) * 100
        if rec_tipo else 0
    )

    receita_total   = kpis["receita_raw"]
    capacidade_ociosa = 100 - kpis["ocupacao_raw"]

    if len(mensal) >= 2 and mensal["Receita"].iloc[-2] != 0:
        mom_receita = (mensal["Receita"].iloc[-1] - mensal["Receita"].iloc[-2]) / mensal["Receita"].iloc[-2] * 100
        mom_signal  = "▲" if mom_receita >= 0 else "▼"
        mom_cor     = T["green"] if mom_receita >= 0 else T["red"]
        mom_txt     = (
            f"<span style='color:{mom_cor}'>{mom_signal} {abs(mom_receita):.1f}%</span> "
            f"vs mês anterior"
        )
    else:
        mom_txt = "—"
        mom_receita = 0

    # ── PAINEL DE ALERTAS ─────────────────────────────────────────────────
    alertas_criticos  = []
    alertas_atencao   = []

    # Verifica cada cidade
    for _, row in por_cidade.iterrows():
        cidade = row["Cidade"]
        ocup   = row["Ocupacao"]
        aval   = row["Avaliacao"]

        if ocup < _OCUP_CRITICO:
            alertas_criticos.append(_alerta(
                "🔴", f"Ocupação crítica — {cidade}",
                f"Taxa de ocupação de apenas {ocup:.1f}% (limite mínimo: {_OCUP_CRITICO:.0f}%).",
                T["red"],
                f"Acionar campanhas de last-minute e parcerias com OTAs para {cidade} imediatamente.",
            ))
        elif ocup < _OCUP_ATENCAO:
            alertas_atencao.append(_alerta(
                "🟡", f"Ocupação abaixo da meta — {cidade}",
                f"Taxa de ocupação de {ocup:.1f}% (meta: {_OCUP_ATENCAO:.0f}%).",
                T["amber"],
                f"Revisar estratégia de preços e disponibilidade em {cidade}.",
            ))

        if aval < _AVAL_CRITICO:
            alertas_criticos.append(_alerta(
                "🔴", f"Avaliação crítica — {cidade}",
                f"Nota média de {aval:.2f}/5 — abaixo do mínimo aceitável ({_AVAL_CRITICO}).",
                T["red"],
                f"Auditar reclamações online de {cidade} e criar plano de ação em 30 dias.",
            ))
        elif aval < _AVAL_ATENCAO:
            alertas_atencao.append(_alerta(
                "🟡", f"Avaliação em queda — {cidade}",
                f"Nota média de {aval:.2f}/5 (meta: ≥ {_AVAL_ATENCAO}).",
                T["amber"],
                f"Monitorar reviews e reforçar treinamento de atendimento em {cidade}.",
            ))

    # Alerta de tendência de receita negativa
    if mom_receita < -10:
        alertas_criticos.append(_alerta(
            "🔴", "Queda expressiva de receita no último mês",
            f"Receita caiu {abs(mom_receita):.1f}% em relação ao mês anterior.",
            T["red"],
            "Investigar causa da queda e acionar plano de recuperação comercial.",
        ))
    elif mom_receita < 0:
        alertas_atencao.append(_alerta(
            "🟡", "Receita com leve queda no último mês",
            f"Queda de {abs(mom_receita):.1f}% vs mês anterior — monitorar tendência.",
            T["amber"],
            "Reforçar ações de marketing e monitorar os próximos 2 meses.",
        ))

    total_alertas = len(alertas_criticos) + len(alertas_atencao)

    if total_alertas == 0:
        st.markdown(
            f"<div style='background:{T['card']};border-left:4px solid {T['green']};"
            f"border-radius:8px;padding:12px 16px;margin-bottom:16px'>"
            f"<p style='color:{T['green']};font-size:13px;font-weight:700;margin:0'>"
            f"✅ Nenhum alerta crítico — operação dentro dos parâmetros esperados.</p>"
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        badge_cor = T["red"] if alertas_criticos else T["amber"]
        st.markdown(
            f"<p style='color:{badge_cor};font-size:14px;font-weight:700;margin:0 0 8px 0'>"
            f"{'🔴' if alertas_criticos else '🟡'} "
            f"{len(alertas_criticos)} alerta(s) crítico(s) · "
            f"{len(alertas_atencao)} ponto(s) de atenção</p>",
            unsafe_allow_html=True,
        )

        if alertas_criticos:
            st.markdown(
                f"<p style='color:{T['red']};font-size:12px;font-weight:600;"
                f"margin:0 0 4px 0'>Ação imediata necessária</p>",
                unsafe_allow_html=True,
            )
            for html in alertas_criticos:
                st.markdown(html, unsafe_allow_html=True)

        if alertas_atencao:
            st.markdown(
                f"<p style='color:{T['amber']};font-size:12px;font-weight:600;"
                f"margin:8px 0 4px 0'>Monitorar nos próximos 30 dias</p>",
                unsafe_allow_html=True,
            )
            for html in alertas_atencao:
                st.markdown(html, unsafe_allow_html=True)

    st.markdown("---")

    # ── INSIGHTS ESTRATÉGICOS ─────────────────────────────────────────────
    st.markdown(
        f"<p style='color:{T['text']};font-size:14px;font-weight:700;margin:0 0 10px 0'>"
        "Principais conclusões do período</p>",
        unsafe_allow_html=True,
    )

    insights = [
        (
            "💰 Receita & Volume",
            f"**{top_cidade['Cidade']} ({top_cidade['Estado']})** lidera em receita com "
            f"**R$ {top_cidade['Receita']/1e6:.1f}M** acumulados no período.",
            f"Replicar o mix de serviços e estratégia de precificação de {top_cidade['Cidade']} "
            "nos destinos com desempenho abaixo da média.",
        ),
        (
            "🏛️ Destaque Estadual",
            f"**{top_estado['Estado_Nome']}** domina com **R$ {top_estado['Receita']/1e6:.1f}M** "
            f"— {top_estado['Receita']/receita_total*100:.0f}% do total filtrado.",
            "Analisar as práticas do estado líder e desenvolver programa de capacitação "
            "regional para elevar os estados com menor participação.",
        ),
        (
            "⚖️ Equilíbrio entre Tipos",
            f"Hotel, Pousada e Agência têm receitas com variação de **{dif_pct:.0f}%** "
            "entre o tipo mais e menos rentável.",
            "Fortalecer parcerias entre agências e meios de hospedagem para criar "
            "pacotes integrados e aumentar o ticket médio.",
        ),
        (
            "📅 Sazonalidade",
            f"**{best_ocup['Mes_PT']}** tem a maior ocupação ({best_ocup['Ocupacao']:.1f}%); "
            f"**{worst_ocup['Mes_PT']}** a menor ({worst_ocup['Ocupacao']:.1f}%).",
            f"Adotar preços premium em {best_ocup['Mes_PT']} "
            f"e promoções para aquecer {worst_ocup['Mes_PT']}.",
        ),
        (
            "👥 Pico de Demanda",
            f"**{best_cli['Mes_PT']}** concentra o maior volume de clientes "
            f"({best_cli['Clientes']:,}).".replace(",", "."),
            f"Garantir máxima disponibilidade e equipes reforçadas em {best_cli['Mes_PT']}.",
        ),
        (
            "🏗️ Capacidade Ociosa",
            f"Ocupação média de **{kpis['ocupacao']}** indica ~"
            f"**{capacidade_ociosa:.0f}%** de capacidade não utilizada.",
            "Tarifas de last-minute e parcerias com OTAs (Booking, Airbnb) "
            "para reduzir ociosidade sem depreciar a marca.",
        ),
        (
            "📈 Tendência de Receita",
            f"Variação no último mês: {mom_txt}.",
            "Monitorar com alertas mensais para desvios acima de ±10% "
            "e ajustar campanhas preventivamente.",
        ),
        (
            "🏆 Referência do Setor",
            f"**{best_aval['Cidade']}** lidera em satisfação ({best_aval['Avaliacao']:.2f}/5): "
            "modelo de boas práticas para as demais cidades.",
            f"Documentar os processos de {best_aval['Cidade']} "
            "e disseminar como programa de benchmarking regional.",
        ),
    ]

    cols = st.columns(2)
    for i, (titulo, texto, acao) in enumerate(insights):
        with cols[i % 2]:
            st.markdown(_insight_card(titulo, texto, acao), unsafe_allow_html=True)
