FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# Dependências de sistema
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Dependências Python
COPY pyproject.toml .
COPY uv.lock* .

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

RUN uv sync --frozen

# Código da aplicação
COPY . .

ENV PYTHONUNBUFFERED=1

EXPOSE 8501

CMD ["uv", "run", "streamlit", "run", "app/frontend/app.py", \
     "--server.port=8501", "--server.address=0.0.0.0"]
