"""
Serviço de dados: carregamento, transformação e agregações.
"""

from __future__ import annotations

import io
from typing import Any

import pandas as pd
import streamlit as st

from app.backend.config import (
    COLUNAS,
    DATA_PATH,
    ESTADO_NOME,
    MES_ORDER,
    MES_PT,
)

# Colunas obrigatórias para validação de arquivos externos
COLUNAS_OBRIGATORIAS: list[str] = list(COLUNAS.values())


def validar_colunas(df: pd.DataFrame) -> list[str]:
    """Retorna lista de colunas obrigatórias ausentes no DataFrame."""
    return [c for c in COLUNAS_OBRIGATORIAS if c not in df.columns]


def _preparar(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica transformações comuns (Mes_Ord, Mes_PT, Estado_Nome)."""
    df["Mes_Ord"] = pd.Categorical(
        df[COLUNAS["mes"]], categories=MES_ORDER, ordered=True
    )
    df["Mes_PT"] = df[COLUNAS["mes"]].map(MES_PT)
    df["Estado_Nome"] = df[COLUNAS["estado"]].map(ESTADO_NOME)
    df = df.sort_values("Mes_Ord").reset_index(drop=True)
    return df


@st.cache_data
def load_data() -> pd.DataFrame:
    """Carrega e prepara o DataFrame padrão (base_dados.xlsx) com cache."""
    df = pd.read_excel(DATA_PATH)
    return _preparar(df)


@st.cache_data
def load_uploaded(file_bytes: bytes, file_name: str) -> tuple[pd.DataFrame, list[str]]:
    """
    Carrega um arquivo enviado pelo usuário (xlsx ou csv).

    Retorna (df_preparado, erros). Se erros não estiver vazio, o df é inválido
    e o chamador deve usar load_data() como fallback.
    """
    if file_name.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
    else:
        df = pd.read_excel(io.BytesIO(file_bytes))

    erros = validar_colunas(df)
    if erros:
        return df, erros

    return _preparar(df), []


def apply_filters(
    df: pd.DataFrame,
    estados: list[str],
    tipos: list[str],
    meses_pt: list[str],
    cidades: list[str],
) -> pd.DataFrame:
    """Aplica filtros ao DataFrame e retorna o subconjunto."""
    mask = (
        df[COLUNAS["estado"]].isin(estados)
        & df[COLUNAS["tipo"]].isin(tipos)
        & df["Mes_PT"].isin(meses_pt)
        & df[COLUNAS["cidade"]].isin(cidades)
    )
    return df[mask].copy()


def aggregate(df: pd.DataFrame) -> dict:
    """Computa todas as agregações usadas nos gráficos."""
    col = COLUNAS

    mensal = (
        df.groupby("Mes_Ord", observed=True)
        .agg(
            Receita=(col["receita"], "sum"),
            Clientes=(col["clientes"], "sum"),
            Ocupacao=(col["ocupacao"], "mean"),
        )
        .reset_index()
    )
    mensal["Mes_PT"] = mensal["Mes_Ord"].map(MES_PT)

    por_tipo = (
        df.groupby(col["tipo"])
        .agg(
            Receita=(col["receita"], "sum"),
            Avaliacao=(col["avaliacao"], "mean"),
            Ocupacao=(col["ocupacao"], "mean"),
        )
        .reset_index()
    )

    por_estado = (
        df.groupby([col["estado"], "Estado_Nome"])
        .agg(
            Receita=(col["receita"], "sum"),
            Ocupacao=(col["ocupacao"], "mean"),
            Avaliacao=(col["avaliacao"], "mean"),
        )
        .reset_index()
        .sort_values("Receita", ascending=False)
    )

    por_cidade = (
        df.groupby([col["cidade"], col["estado"]])
        .agg(
            Receita=(col["receita"], "sum"),
            Clientes=(col["clientes"], "sum"),
            Ocupacao=(col["ocupacao"], "mean"),
            Avaliacao=(col["avaliacao"], "mean"),
        )
        .reset_index()
    )

    sazon = (
        df.groupby(["Mes_Ord", col["tipo"]], observed=True)
        .agg(Receita=(col["receita"], "sum"))
        .reset_index()
    )
    sazon["Mes_PT"] = sazon["Mes_Ord"].map(MES_PT)

    heat = (
        df.groupby([col["cidade"], "Mes_Ord"], observed=True)[col["receita"]]
        .sum()
        .unstack(fill_value=0)
    )
    if not heat.empty:
        ordem = por_cidade.sort_values("Receita", ascending=True)[col["cidade"]].tolist()
        heat = heat.reindex([c for c in ordem if c in heat.index])

    aval_rank = (
        por_cidade[[col["cidade"], col["estado"], "Avaliacao"]]
        .sort_values("Avaliacao", ascending=True)
        .reset_index(drop=True)
    )

    aval_tipo = (
        df.groupby([col["estado"], col["tipo"]])[col["avaliacao"]]
        .mean()
        .reset_index()
    )
    aval_tipo["Estado_Nome"] = aval_tipo[col["estado"]].map(ESTADO_NOME)

    # ── Scorecard: ranking composto por cidade ────────────────────────────
    if not por_cidade.empty:
        receita_max  = por_cidade["Receita"].max()
        ocupacao_max = por_cidade["Ocupacao"].max()
        aval_max_v   = por_cidade["Avaliacao"].max()
        clientes_max = por_cidade["Clientes"].max()

        scorecard = por_cidade.copy()
        scorecard["Score"] = (
            0.40 * (scorecard["Receita"]  / receita_max  if receita_max  else 0) +
            0.30 * (scorecard["Ocupacao"] / ocupacao_max if ocupacao_max else 0) +
            0.20 * (scorecard["Avaliacao"]/ aval_max_v   if aval_max_v   else 0) +
            0.10 * (scorecard["Clientes"] / clientes_max if clientes_max else 0)
        ) * 100
        scorecard = scorecard.sort_values("Score", ascending=False).reset_index(drop=True)
        scorecard["Rank"] = scorecard.index + 1
    else:
        scorecard = por_cidade.copy()
        scorecard["Score"] = 0
        scorecard["Rank"]  = 0

    # ── Índice de sazonalidade por mês ────────────────────────────────────
    if not mensal.empty and mensal["Receita"].mean() > 0:
        sazon_idx = mensal[["Mes_PT", "Receita", "Ocupacao"]].copy()
        sazon_idx["Indice_Receita"]  = sazon_idx["Receita"]  / sazon_idx["Receita"].mean() * 100
        sazon_idx["Indice_Ocupacao"] = sazon_idx["Ocupacao"] / sazon_idx["Ocupacao"].mean() * 100
    else:
        sazon_idx = mensal[["Mes_PT", "Receita", "Ocupacao"]].copy() if not mensal.empty else mensal
        sazon_idx["Indice_Receita"]  = 100
        sazon_idx["Indice_Ocupacao"] = 100

    # ── Pareto: receita acumulada por cidade ──────────────────────────────
    pareto = por_cidade[["Cidade", "Estado", "Receita"]].sort_values("Receita", ascending=False).reset_index(drop=True)
    if pareto["Receita"].sum() > 0:
        pareto["Receita_Pct"]  = pareto["Receita"] / pareto["Receita"].sum() * 100
        pareto["Receita_Acum"] = pareto["Receita_Pct"].cumsum()
    else:
        pareto["Receita_Pct"]  = 0
        pareto["Receita_Acum"] = 0

    # ── RevPAR proxy: receita por ponto de ocupação ───────────────────────
    if not por_cidade.empty:
        por_cidade_ext = por_cidade.copy()
        por_cidade_ext["RevPAR"] = por_cidade_ext.apply(
            lambda r: r["Receita"] / r["Ocupacao"] if r["Ocupacao"] > 0 else 0, axis=1
        )
        por_cidade_ext["RevPorCliente"] = por_cidade_ext.apply(
            lambda r: r["Receita"] / r["Clientes"] if r["Clientes"] > 0 else 0, axis=1
        )
    else:
        por_cidade_ext = por_cidade.copy()
        por_cidade_ext["RevPAR"]        = 0
        por_cidade_ext["RevPorCliente"] = 0

    # ── Tendência por Estado × Mês ────────────────────────────────────────
    tend_estado = (
        df.groupby([col["estado"], "Mes_Ord"], observed=True)
        .agg(
            Receita=(col["receita"], "sum"),
            Ocupacao=(col["ocupacao"], "mean"),
            Clientes=(col["clientes"], "sum"),
        )
        .reset_index()
    )
    tend_estado["Mes_PT"]     = tend_estado["Mes_Ord"].map(MES_PT)
    tend_estado["Estado_Nome"] = tend_estado[col["estado"]].map(ESTADO_NOME)

    # ── Avaliação por Mês (evolução temporal) ────────────────────────────
    aval_mensal = (
        df.groupby("Mes_Ord", observed=True)
        .agg(Avaliacao=(col["avaliacao"], "mean"))
        .reset_index()
    )
    aval_mensal["Mes_PT"] = aval_mensal["Mes_Ord"].map(MES_PT)

    # ── Clientes por Tipo × Mês ───────────────────────────────────────────
    clientes_tipo = (
        df.groupby(["Mes_Ord", col["tipo"]], observed=True)
        .agg(Clientes=(col["clientes"], "sum"))
        .reset_index()
    )
    clientes_tipo["Mes_PT"] = clientes_tipo["Mes_Ord"].map(MES_PT)

    # ── Clientes por Estado ───────────────────────────────────────────────
    clientes_estado = (
        df.groupby([col["estado"], "Estado_Nome"])
        .agg(Clientes=(col["clientes"], "sum"))
        .reset_index()
        .sort_values("Clientes", ascending=False)
    )

    return {
        "mensal": mensal,
        "por_tipo": por_tipo,
        "por_estado": por_estado,
        "por_cidade": por_cidade,
        "sazon": sazon,
        "heat": heat,
        "aval_rank": aval_rank,
        "aval_tipo": aval_tipo,
        "scorecard": scorecard,
        "sazon_idx": sazon_idx,
        "pareto": pareto,
        "por_cidade_ext": por_cidade_ext,
        "tend_estado": tend_estado,
        "aval_mensal": aval_mensal,
        "clientes_tipo": clientes_tipo,
        "clientes_estado": clientes_estado,
    }


def recalcular_scorecard(
    por_cidade,
    w_receita: float = 0.40,
    w_ocupacao: float = 0.30,
    w_avaliacao: float = 0.20,
    w_clientes: float = 0.10,
):
    """Recalcula o scorecard com pesos customizados (devem somar 1.0)."""
    if por_cidade.empty:
        return por_cidade

    receita_max  = por_cidade["Receita"].max()
    ocupacao_max = por_cidade["Ocupacao"].max()
    aval_max_v   = por_cidade["Avaliacao"].max()
    clientes_max = por_cidade["Clientes"].max()

    sc = por_cidade.copy()
    sc["Score"] = (
        w_receita   * (sc["Receita"]  / receita_max  if receita_max  else 0) +
        w_ocupacao  * (sc["Ocupacao"] / ocupacao_max if ocupacao_max else 0) +
        w_avaliacao * (sc["Avaliacao"]/ aval_max_v   if aval_max_v   else 0) +
        w_clientes  * (sc["Clientes"] / clientes_max if clientes_max else 0)
    ) * 100
    sc = sc.sort_values("Score", ascending=False).reset_index(drop=True)
    sc["Rank"] = sc.index + 1
    return sc
