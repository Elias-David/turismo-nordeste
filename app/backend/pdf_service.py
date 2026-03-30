"""
Serviço de geração de PDF do relatório executivo.
Usa ReportLab para gerar um PDF com KPIs, gráficos e insights.
"""

from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ─── Paleta print-friendly (fundo branco, alto contraste) ────────────────
_DARK    = colors.HexColor("#1a1a2e")
_BG2     = colors.HexColor("#eef1f8")
_ACCENT  = colors.HexColor("#005f8a")   # azul escuro (legível em B&W)
_GOLD    = colors.HexColor("#8a6800")   # dourado escuro
_GREEN   = colors.HexColor("#15803d")   # verde escuro
_RED     = colors.HexColor("#b91c1c")   # vermelho escuro
_MUTED   = colors.HexColor("#555e6e")
_TEXT    = colors.HexColor("#1a1a2e")
_WHITE   = colors.white
_GRID    = colors.HexColor("#cccccc")


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", fontName="Helvetica-Bold", fontSize=18,
            textColor=_ACCENT, spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", fontName="Helvetica", fontSize=10,
            textColor=_MUTED, spaceAfter=12,
        ),
        "section": ParagraphStyle(
            "section", fontName="Helvetica-Bold", fontSize=13,
            textColor=_GOLD, spaceBefore=14, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica", fontSize=9,
            textColor=colors.black, spaceAfter=4, leading=13,
        ),
        "insight_title": ParagraphStyle(
            "insight_title", fontName="Helvetica-Bold", fontSize=9,
            textColor=_ACCENT, spaceAfter=2,
        ),
        "insight_body": ParagraphStyle(
            "insight_body", fontName="Helvetica", fontSize=8,
            textColor=colors.HexColor("#333333"), spaceAfter=2, leading=12,
        ),
        "insight_action": ParagraphStyle(
            "insight_action", fontName="Helvetica-Oblique", fontSize=8,
            textColor=colors.HexColor("#555555"), spaceAfter=6, leading=12,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer", fontName="Helvetica-Oblique", fontSize=7,
            textColor=_MUTED, spaceAfter=4,
        ),
    }


def _kpi_table(kpis: dict, agg: dict) -> Table:
    scorecard    = agg.get("scorecard")
    por_cidade_e = agg.get("por_cidade_ext")
    pareto       = agg.get("pareto")

    top3_pct        = pareto["Receita_Pct"].head(3).sum() if pareto is not None and not pareto.empty else 0
    rev_por_cliente = por_cidade_e["RevPorCliente"].mean() if por_cidade_e is not None and not por_cidade_e.empty else 0
    revpar_medio    = por_cidade_e["RevPAR"].mean() if por_cidade_e is not None and not por_cidade_e.empty else 0
    score_lider     = scorecard["Score"].iloc[0] if scorecard is not None and not scorecard.empty else 0
    lider_cidade    = scorecard["Cidade"].iloc[0] if scorecard is not None and not scorecard.empty else "—"

    data = [
        ["Indicador", "Valor", "Indicador", "Valor"],
        ["Receita Total Anual",   kpis["receita"],   "Concentração Top 3",    f"{top3_pct:.0f}% receita"],
        ["Clientes Atendidos",    kpis["clientes"],  "Ticket Médio",          f"R$ {rev_por_cliente/1e3:.1f}k"],
        ["Ocupação Média",        kpis["ocupacao"],  "RevPAR Proxy",          f"R$ {revpar_medio/1e3:.1f}k"],
        ["Avaliação Média",       kpis["avaliacao"], f"Score Líder ({lider_cidade})", f"{score_lider:.0f}/100"],
    ]

    col_w = [4.5*cm, 3*cm, 4.5*cm, 3*cm]
    t = Table(data, colWidths=col_w)
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#1a2035")),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  _ACCENT),
        ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0),  9),
        ("BACKGROUND",  (0, 1), (-1, -1), colors.HexColor("#f4f6fb")),
        ("FONTNAME",    (0, 1), (0, -1),  "Helvetica-Bold"),
        ("FONTNAME",    (2, 1), (2, -1),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 1), (-1, -1), 9),
        ("TEXTCOLOR",   (1, 1), (1, -1),  colors.HexColor("#0077aa")),
        ("TEXTCOLOR",   (3, 1), (3, -1),  colors.HexColor("#0077aa")),
        ("ALIGN",       (1, 0), (1, -1),  "CENTER"),
        ("ALIGN",       (3, 0), (3, -1),  "CENTER"),
        ("GRID",        (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef1f8")]),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def _cidade_table(agg: dict) -> Table:
    scorecard = agg.get("scorecard")
    if scorecard is None or scorecard.empty:
        return None

    header = ["#", "Cidade", "Estado", "Receita Total", "Ocup. Média", "Avaliação", "Score"]
    rows = [header]
    for _, r in scorecard.iterrows():
        ocup_val = r["Ocupacao"]
        aval_val = r["Avaliacao"]

        # Cor de alerta: ocupação < 60 ou avaliação < 3.8
        rows.append([
            str(int(r["Rank"])),
            r["Cidade"],
            r["Estado"],
            f"R$ {r['Receita']/1e6:.2f}M",
            f"{ocup_val:.1f}%",
            f"{aval_val:.2f}",
            f"{r['Score']:.1f}",
        ])

    col_w = [0.8*cm, 3.5*cm, 1.5*cm, 2.8*cm, 2.2*cm, 2.2*cm, 2*cm]
    t = Table(rows, colWidths=col_w)

    style = [
        ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#1a2035")),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  _ACCENT),
        ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 8),
        ("GRID",        (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
        ("ALIGN",       (1, 1), (1, -1),  "LEFT"),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef1f8")]),
    ]

    # Alertas visuais por linha
    for i, row in enumerate(scorecard.itertuples(), start=1):
        if row.Ocupacao < 60:
            style.append(("BACKGROUND", (4, i), (4, i), colors.HexColor("#ffeaea")))
            style.append(("TEXTCOLOR",  (4, i), (4, i), _RED))
        elif row.Ocupacao >= 75:
            style.append(("TEXTCOLOR",  (4, i), (4, i), colors.HexColor("#15803d")))

        if row.Avaliacao < 3.8:
            style.append(("BACKGROUND", (5, i), (5, i), colors.HexColor("#ffeaea")))
            style.append(("TEXTCOLOR",  (5, i), (5, i), _RED))
        elif row.Avaliacao >= 4.3:
            style.append(("TEXTCOLOR",  (5, i), (5, i), colors.HexColor("#15803d")))

    t.setStyle(TableStyle(style))
    return t


def _insights_section(agg: dict, kpis: dict, styles: dict) -> list:
    """Gera os blocos de insights derivados dos dados."""
    por_cidade = agg.get("por_cidade")
    por_estado = agg.get("por_estado")
    mensal     = agg.get("mensal")
    aval_rank  = agg.get("aval_rank")
    por_tipo   = agg.get("por_tipo")

    if por_cidade is None or por_cidade.empty:
        return []

    top_cidade = por_cidade.sort_values("Receita", ascending=False).iloc[0]
    top_estado = por_estado.iloc[0]
    pior_aval  = aval_rank.iloc[0]
    best_aval  = aval_rank.iloc[-1]
    best_ocup  = mensal.loc[mensal["Ocupacao"].idxmax()]
    worst_ocup = mensal.loc[mensal["Ocupacao"].idxmin()]
    best_cli   = mensal.loc[mensal["Clientes"].idxmax()]
    rec_tipo   = por_tipo.set_index("Tipo de Empreendimento")["Receita"].to_dict()
    dif_pct    = (
        (max(rec_tipo.values()) - min(rec_tipo.values())) / max(rec_tipo.values()) * 100
        if rec_tipo else 0
    )
    receita_total    = kpis["receita_raw"]
    capacidade_ociosa = 100 - kpis["ocupacao_raw"]

    insights = [
        ("💰 Receita & Volume",
         f"{top_cidade['Cidade']} ({top_cidade['Estado']}) lidera em receita com "
         f"R$ {top_cidade['Receita']/1e6:.1f}M acumulados no período.",
         f"Replicar o mix de serviços de {top_cidade['Cidade']} nos destinos abaixo da média."),

        ("🏛️ Destaque Estadual",
         f"{top_estado['Estado_Nome']} domina com R$ {top_estado['Receita']/1e6:.1f}M "
         f"— {top_estado['Receita']/receita_total*100:.0f}% do total.",
         "Desenvolver programa de capacitação regional baseado nas práticas do estado líder."),

        ("⚖️ Equilíbrio entre Tipos",
         f"Hotel, Pousada e Agência têm variação de apenas {dif_pct:.0f}% entre si.",
         "Fortalecer parcerias entre agências e hospedagens para pacotes integrados."),

        ("📅 Sazonalidade",
         f"{best_ocup['Mes_PT']} tem maior ocupação ({best_ocup['Ocupacao']:.1f}%); "
         f"{worst_ocup['Mes_PT']} a menor ({worst_ocup['Ocupacao']:.1f}%).",
         f"Precificação dinâmica: premium em {best_ocup['Mes_PT']}, promoções em {worst_ocup['Mes_PT']}."),

        ("👥 Pico de Demanda",
         f"{best_cli['Mes_PT']} concentra o maior volume de clientes ({int(best_cli['Clientes']):,}).".replace(",", "."),
         f"Garantir disponibilidade máxima e equipes reforçadas em {best_cli['Mes_PT']}."),

        ("🏗️ Capacidade Ociosa",
         f"Ocupação média de {kpis['ocupacao']} indica ~{capacidade_ociosa:.0f}% de capacidade não utilizada.",
         "Implementar tarifas de last-minute e parcerias com OTAs para reduzir ociosidade."),

        ("⚠️ Atenção à Experiência",
         f"{pior_aval['Cidade']} tem a menor avaliação ({pior_aval['Avaliacao']:.2f}/5).",
         f"Auditar reviews de {pior_aval['Cidade']} e criar plano de ação em 90 dias."),

        ("🏆 Referência do Setor",
         f"{best_aval['Cidade']} lidera em satisfação ({best_aval['Avaliacao']:.2f}/5).",
         f"Documentar processos de {best_aval['Cidade']} e disseminar como benchmarking regional."),
    ]

    elements = []
    for titulo, texto, acao in insights:
        elements.append(Paragraph(titulo, styles["insight_title"]))
        elements.append(Paragraph(texto,  styles["insight_body"]))
        elements.append(Paragraph(f"→ {acao}", styles["insight_action"]))

    return elements


def gerar_pdf(kpis: dict, agg: dict) -> bytes:
    """
    Gera o relatório executivo em PDF e retorna os bytes.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=1.8*cm,  bottomMargin=1.8*cm,
    )

    styles = _styles()
    now    = datetime.now().strftime("%d/%m/%Y %H:%M")
    story  = []

    # ── Cabeçalho ─────────────────────────────────────────────────────────
    story.append(Paragraph("🏖️ TURISMO DO NORDESTE BRASILEIRO", styles["title"]))
    story.append(Paragraph(f"Relatório Executivo de Desempenho · Gerado em {now}", styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color=_ACCENT, spaceAfter=10))

    # ── KPIs ──────────────────────────────────────────────────────────────
    story.append(Paragraph("Indicadores-Chave de Desempenho", styles["section"]))
    story.append(_kpi_table(kpis, agg))
    story.append(Spacer(1, 0.4*cm))

    # ── Tabela de cidades ─────────────────────────────────────────────────
    story.append(Paragraph("Ranking de Cidades — Score Composto", styles["section"]))
    story.append(Paragraph(
        "Score = Receita (40%) + Ocupação (30%) + Avaliação (20%) + Clientes (10%). "
        "Vermelho = abaixo do limiar crítico · Verde = acima da média.",
        styles["body"],
    ))
    cidade_tbl = _cidade_table(agg)
    if cidade_tbl:
        story.append(cidade_tbl)
    story.append(Spacer(1, 0.4*cm))

    # ── Insights ──────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.3, color=_GOLD, spaceAfter=4))
    story.append(Paragraph("Principais Insights & Recomendações", styles["section"]))
    story.extend(_insights_section(agg, kpis, styles))
    story.append(Spacer(1, 0.3*cm))

    # ── Rodapé / disclaimer ───────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.3, color=_MUTED, spaceAfter=4))
    story.append(Paragraph(
        "Dados fictícios para fins analíticos · Dashboard interativo: http://localhost:8501 · "
        "Desenvolvido com Python + Plotly + Streamlit",
        styles["disclaimer"],
    ))

    doc.build(story)
    return buf.getvalue()
