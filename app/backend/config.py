"""
Configurações centralizadas da aplicação.
"""

from __future__ import annotations

from pathlib import Path

# ─── Caminhos ─────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent.parent  # raiz do projeto
DATA_PATH = ROOT / "app" / "backend" / "data" / "base_dados.xlsx"

# ─── Domínio temporal ─────────────────────────────────────────────────────
MES_ORDER: list[str] = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

MES_PT: dict[str, str] = {
    "January": "Jan", "February": "Fev", "March": "Mar", "April": "Abr",
    "May": "Mai", "June": "Jun", "July": "Jul", "August": "Ago",
    "September": "Set", "October": "Out", "November": "Nov", "December": "Dez",
}

# ─── Domínio geográfico ───────────────────────────────────────────────────
ESTADO_NOME: dict[str, str] = {
    "CE": "Ceará",
    "RN": "R.G.Norte",
    "PE": "Pernambuco",
    "PI": "Piauí",
}

COLUNAS: dict[str, str] = {
    "mes": "Mes",
    "estado": "Estado",
    "cidade": "Cidade",
    "tipo": "Tipo de Empreendimento",
    "receita": "Receita Mensal (R$)",
    "clientes": "Numero de Clientes",
    "ocupacao": "Taxa de Ocupacao (%)",
    "avaliacao": "Avaliacao Media (1-5)",
}

# ─── Paleta de cores ──────────────────────────────────────────────────────
CORES_TIPO: dict[str, str] = {
    "Hotel":   "#4e9af1",   # azul médio
    "Pousada": "#f4a340",   # âmbar
    "Agencia": "#56cfb2",   # verde-água
}

CORES_ESTADO: dict[str, str] = {
    "CE": "#e05c5c",   # coral
    "RN": "#5b9bd5",   # azul aço
    "PE": "#3dbf9e",   # verde-esmeralda
    "PI": "#f0c040",   # dourado suave
}

# ─── Tema visual ──────────────────────────────────────────────────────────
TEMA: dict[str, str] = {
    "bg":     "#0d1117",   # quase preto azulado
    "bg2":    "#151c28",   # azul-marinho escuro
    "card":   "#1a2235",   # card ligeiramente mais claro
    "text":   "#e2e8f4",   # branco suave
    "muted":  "#7a8aa0",   # cinza-azulado
    "accent": "#4e9af1",   # azul médio (primário)
    "amber":  "#f4a340",   # âmbar (destaques secundários)
    "gold":   "#e8c84a",   # dourado menos saturado
    "grid":   "#1e2d42",   # grade sutil azul-escuro
    "green":  "#34d399",   # verde esmeralda suave
    "red":    "#f87171",   # vermelho coral suave
    # aliases de compatibilidade
    "bg_card": "#1a2235",
}
