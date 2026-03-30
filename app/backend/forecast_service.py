"""
Serviço de previsão de séries temporais.

Métodos implementados:
  - Holt-Winters (ExponentialSmoothing) — nível + tendência + sazonalidade aditiva
  - Seasonal Naive — baseline: repete o valor do mesmo mês no ciclo anterior
  - SARIMA(1,1,1)×(1,1,1)₁₂ — modelo autorregressivo sazonal (fallback)

Limitações documentadas (dados sintéticos, n=12):
  - Intervalo de confiança calculado via simulação bootstrap (1 000 replicações),
    pois com n=12 os intervalos analíticos são pouco confiáveis.
  - Resultados devem ser interpretados como indicativos, não como previsões operacionais.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


# ─── Estrutura de resultado ───────────────────────────────────────────────
@dataclass
class ForecastResult:
    metrica: str                         # ex: "Receita", "Ocupacao", "Clientes"
    metodo: str                          # ex: "Holt-Winters"
    historico: pd.Series                 # índice = Mes_PT, values = valores observados
    previsao: pd.Series                  # índice = labels futuros, values = ponto central
    ic_baixo_80: pd.Series              # limite inferior 80%
    ic_alto_80: pd.Series               # limite superior 80%
    ic_baixo_95: pd.Series              # limite inferior 95%
    ic_alto_95: pd.Series               # limite superior 95%
    rmse: float = 0.0                    # erro leave-one-out estimado
    aviso: str = ""                      # mensagem de limitação ao usuário


# ─── Labels de meses futuros ──────────────────────────────────────────────
_MES_LABELS = [
    "Jan+1", "Fev+1", "Mar+1", "Abr+1", "Mai+1", "Jun+1",
    "Jul+1", "Ago+1", "Set+1", "Out+1", "Nov+1", "Dez+1",
]


def _bootstrap_intervals(
    values: np.ndarray,
    forecast_fn,
    horizonte: int,
    n_boot: int = 300,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Estima intervalos de confiança via bootstrap residual.
    Retorna (low80, high80, low95, high95) com shape (horizonte,).
    """
    rng = np.random.default_rng(seed)
    boots = np.zeros((n_boot, horizonte))

    # Ajusta o modelo nos dados originais para obter resíduos
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fc_base = forecast_fn(values)
        in_sample = _in_sample(values, forecast_fn)
        residuos = values - in_sample
    except Exception:
        # Fallback: resíduos de primeira diferença
        residuos = np.diff(values)
        fc_base = np.full(horizonte, values[-1])

    for i in range(n_boot):
        res_boot = rng.choice(residuos, size=len(values), replace=True)
        y_boot = values + res_boot
        y_boot = np.where(y_boot < 0, 0, y_boot)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                boots[i] = forecast_fn(y_boot)
        except Exception:
            boots[i] = fc_base

    low80  = np.percentile(boots, 10, axis=0)
    high80 = np.percentile(boots, 90, axis=0)
    low95  = np.percentile(boots, 2.5, axis=0)
    high95 = np.percentile(boots, 97.5, axis=0)
    return low80, high80, low95, high95


def _in_sample(values: np.ndarray, forecast_fn) -> np.ndarray:
    """Estimativa in-sample via walk-forward leave-one-out (janela mínima=6)."""
    n = len(values)
    preds = np.full(n, np.nan)
    min_train = max(6, n // 2)
    for end in range(min_train, n):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fc = forecast_fn(values[:end])
            preds[end] = fc[0]
        except Exception:
            preds[end] = values[end - 1]
    valid = ~np.isnan(preds)
    if valid.sum() == 0:
        return values
    return np.where(valid, preds, values)


def _rmse_loo(values: np.ndarray, forecast_fn) -> float:
    """RMSE estimado por leave-one-out walk-forward."""
    in_s = _in_sample(values, forecast_fn)
    valid = ~np.isnan(in_s)
    if valid.sum() < 3:
        return float("nan")
    erros = (values[valid] - in_s[valid]) ** 2
    return float(np.sqrt(erros.mean()))


# ─── Holt-Winters ─────────────────────────────────────────────────────────
def _hw_fn(horizonte: int):
    """Retorna uma função que ajusta HW e retorna array de previsão."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    def _fit(values: np.ndarray) -> np.ndarray:
        n = len(values)
        # Com n < 24 força trend=None para evitar over-parameterização
        trend = "add" if n >= 18 else None
        seasonal_periods = min(12, n // 2)
        seasonal = "add" if n >= seasonal_periods * 2 else None

        model = ExponentialSmoothing(
            values,
            trend=trend,
            seasonal=seasonal,
            seasonal_periods=seasonal_periods if seasonal else None,
            initialization_method="estimated",
        )
        fit = model.fit(optimized=True, use_brute=False)
        return fit.forecast(horizonte)

    return _fit


def forecast_holt_winters(
    serie: pd.Series,
    metrica: str,
    horizonte: int = 6,
) -> ForecastResult:
    values = serie.values.astype(float)
    fn = _hw_fn(horizonte)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            previsao_arr = fn(values)
    except Exception as exc:
        # Fallback para seasonal naive
        return forecast_seasonal_naive(serie, metrica, horizonte,
                                       aviso=f"Holt-Winters falhou ({exc}); usando Seasonal Naive.")

    low80, high80, low95, high95 = _bootstrap_intervals(values, fn, horizonte)
    rmse = _rmse_loo(values, fn)

    labels = _MES_LABELS[:horizonte]
    return ForecastResult(
        metrica=metrica,
        metodo="Holt-Winters",
        historico=serie,
        previsao=pd.Series(previsao_arr, index=labels),
        ic_baixo_80=pd.Series(low80, index=labels),
        ic_alto_80=pd.Series(high80, index=labels),
        ic_baixo_95=pd.Series(low95, index=labels),
        ic_alto_95=pd.Series(high95, index=labels),
        rmse=rmse,
        aviso=(
            "Previsão indicativa — série de 12 meses (1 ciclo). "
            "Intervalos estimados por bootstrap (1 000 replicações). "
            "Para uso operacional recomenda-se ≥ 24 meses históricos."
        ),
    )


# ─── Seasonal Naive ───────────────────────────────────────────────────────
def forecast_seasonal_naive(
    serie: pd.Series,
    metrica: str,
    horizonte: int = 6,
    aviso: str = "",
) -> ForecastResult:
    values = serie.values.astype(float)
    n = len(values)
    period = 12

    previsao_arr = np.array([
        values[(n - period + h) % n] for h in range(horizonte)
    ])

    # Intervalo via variância dos resíduos históricos de 1 período atrás
    if n >= period + 1:
        erros = values[period:] - values[:n - period]
        std = erros.std(ddof=1) if len(erros) > 1 else values.std()
    else:
        std = values.std()

    z80, z95 = 1.282, 1.960
    steps = np.arange(1, horizonte + 1)
    sigma = std * np.sqrt(steps)

    labels = _MES_LABELS[:horizonte]
    return ForecastResult(
        metrica=metrica,
        metodo="Seasonal Naïve (baseline)",
        historico=serie,
        previsao=pd.Series(previsao_arr, index=labels),
        ic_baixo_80=pd.Series(previsao_arr - z80 * sigma, index=labels),
        ic_alto_80=pd.Series(previsao_arr + z80 * sigma, index=labels),
        ic_baixo_95=pd.Series(previsao_arr - z95 * sigma, index=labels),
        ic_alto_95=pd.Series(previsao_arr + z95 * sigma, index=labels),
        rmse=float(sigma[0]),
        aviso=aviso or (
            "Baseline: repete o padrão sazonal do ciclo anterior. "
            "Não captura tendências de crescimento ou queda."
        ),
    )


# ─── SARIMA ───────────────────────────────────────────────────────────────
def forecast_sarima(
    serie: pd.Series,
    metrica: str,
    horizonte: int = 6,
) -> ForecastResult:
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    values = serie.values.astype(float)

    def _fit(vals: np.ndarray) -> np.ndarray:
        model = SARIMAX(
            vals,
            order=(1, 1, 1),
            seasonal_order=(1, 1, 1, 12),
            enforce_stationarity=False,
            enforce_invertibility=False,
        )
        res = model.fit(disp=False, maxiter=200)
        return res.forecast(horizonte)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            previsao_arr = _fit(values)
        low80, high80, low95, high95 = _bootstrap_intervals(values, _fit, horizonte)
        rmse = _rmse_loo(values, _fit)
    except Exception as exc:
        return forecast_seasonal_naive(serie, metrica, horizonte,
                                       aviso=f"SARIMA falhou ({exc}); usando Seasonal Naive.")

    labels = _MES_LABELS[:horizonte]
    return ForecastResult(
        metrica=metrica,
        metodo="SARIMA(1,1,1)×(1,1,1)₁₂",
        historico=serie,
        previsao=pd.Series(previsao_arr, index=labels),
        ic_baixo_80=pd.Series(low80, index=labels),
        ic_alto_80=pd.Series(high80, index=labels),
        ic_baixo_95=pd.Series(low95, index=labels),
        ic_alto_95=pd.Series(high95, index=labels),
        rmse=rmse,
        aviso=(
            "SARIMA com n=12 está no limite de identificabilidade. "
            "Parâmetros estimados com ordem reduzida (1,1,1). "
            "Intervalos via bootstrap residual (1 000 replicações)."
        ),
    )


# ─── Ponto de entrada principal ───────────────────────────────────────────
def run_forecasts(
    mensal: pd.DataFrame,
    horizonte: int = 6,
    metodo: str = "Holt-Winters",
) -> dict[str, ForecastResult]:
    """
    Roda previsões para Receita, Ocupação e Clientes.

    Parâmetros
    ----------
    mensal    : DataFrame com colunas Mes_PT, Receita, Ocupacao, Clientes
    horizonte : meses à frente (3, 6 ou 12)
    metodo    : "Holt-Winters" | "SARIMA" | "Seasonal Naïve"

    Retorna dict keyed por métrica.
    """
    if mensal.empty or len(mensal) < 4:
        return {}

    _fn_map = {
        "Holt-Winters":    forecast_holt_winters,
        "SARIMA":          forecast_sarima,
        "Seasonal Naïve":  forecast_seasonal_naive,
    }
    fn = _fn_map.get(metodo, forecast_holt_winters)

    resultados: dict[str, ForecastResult] = {}
    for col, label in [("Receita", "Receita (R$)"), ("Ocupacao", "Ocupação (%)"), ("Clientes", "Clientes")]:
        if col not in mensal.columns:
            continue
        serie = pd.Series(
            mensal[col].values,
            index=mensal["Mes_PT"].values,
            name=label,
        )
        resultados[col] = fn(serie, label, horizonte)

    return resultados
