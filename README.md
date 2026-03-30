# Turismo Nordeste Dashboard

Dashboard interativo de análise de desempenho do setor de turismo do Nordeste brasileiro.

---

## Sobre

Análise de desempenho de **12 cidades** em **4 estados** (CE, RN, PE, PI) com dados mensais de 12 meses, cobrindo:

- Receita por tipo de empreendimento (Hotel, Pousada, Agência)
- Taxa de ocupação e sazonalidade
- Volume de clientes
- Avaliação média por cidade e estado
- Comparação regional interativa
- Projeção de demanda (Holt-Winters, SARIMA, Seasonal Naïve)
- Exportação de dados em CSV e relatório em PDF

## Abas do Dashboard

| Aba | O que responde |
|---|---|
| **Visão Geral** | KPIs totais, tendências mensais, receita por tipo e estado |
| **Análise Regional** | Heatmap cidade × mês, scatter ocupação × receita, rankings de avaliação |
| **Desempenho** | Scorecard composto, Pareto, RevPAR, simulador de cenários |
| **Tendências** | Evolução por estado, avaliação ao longo do tempo, clientes por tipo |
| **Projeção** | Estimativa de receita, ocupação e clientes para 3, 6 ou 12 meses |
| **Insights** | Painel de alertas prioritários + conclusões estratégicas com recomendações |

## Estrutura

```
turismo-nordeste/
├── app/
│   ├── backend/
│   │   ├── config.py            # Constantes, cores, caminhos
│   │   ├── data_service.py      # Carregamento, filtros e agregações
│   │   ├── forecast_service.py  # Modelos de projeção (HW, SARIMA, Naïve)
│   │   ├── pdf_service.py       # Geração de relatório PDF
│   │   └── data/
│   │       └── base_dados.xlsx  # Base de dados fictícia (12 meses)
│   └── frontend/
│       ├── main.py              # Entrypoint Streamlit
│       ├── charts.py            # Funções Plotly (20 gráficos)
│       ├── config.py            # Configurações do frontend
│       └── _pages/
│           ├── overview.py
│           ├── analise_regional.py
│           ├── desempenho.py
│           ├── tendencias.py
│           ├── previsao.py
│           └── insights.py
├── assets/
│   └── dashboard_turismo.png
├── Dockerfile
├── Makefile
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

## Instalação

### Com uv (recomendado)

```bash
# Instalar uv (caso não tenha)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Configurar ambiente completo
make dev

# Iniciar o dashboard
make run
```

### Com pip

```bash
pip install -r requirements.txt
streamlit run app/frontend/main.py
```

O dashboard estará disponível em `http://localhost:8501`.

## Upload de dados

O dashboard aceita arquivos externos via sidebar. Envie um `.xlsx` ou `.csv` com as colunas:

| Coluna | Tipo |
|---|---|
| `Mes` | texto (January, February…) |
| `Estado` | texto (CE, RN, PE, PI…) |
| `Cidade` | texto |
| `Tipo de Empreendimento` | texto (Hotel, Pousada, Agencia) |
| `Receita Mensal (R$)` | numérico |
| `Numero de Clientes` | inteiro |
| `Taxa de Ocupacao (%)` | numérico |
| `Avaliacao Media (1-5)` | numérico |

Caso o arquivo esteja incompleto, o dashboard mantém a base padrão e exibe as colunas ausentes.

## Deploy — Docker

```bash
docker build -t turismo-nordeste .
docker run -p 8501:8501 turismo-nordeste
```

## Deploy — Streamlit Community Cloud (gratuito)

1. Faça fork deste repositório no GitHub
2. Acesse [share.streamlit.io](https://share.streamlit.io)
3. Conecte o repositório e selecione `app/frontend/main.py`
4. Clique em **Deploy**

## Comandos disponíveis

```
make install   Instala dependências
make dev       Configura ambiente completo
make run       Inicia o dashboard
make lint      Verifica código com ruff
make clean     Remove cache
```

## Tecnologias

| Ferramenta | Uso |
|---|---|
| [Streamlit](https://streamlit.io) | Interface web interativa |
| [Plotly](https://plotly.com/python/) | Gráficos interativos |
| [Pandas](https://pandas.pydata.org) | Manipulação de dados |
| [statsmodels](https://www.statsmodels.org) | Modelos de projeção (HW, SARIMA) |
| [ReportLab](https://www.reportlab.com) | Geração de PDF |
| [uv](https://github.com/astral-sh/uv) | Gerenciamento de pacotes |
| [ruff](https://github.com/astral-sh/ruff) | Linting e formatação |
