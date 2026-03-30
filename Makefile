.PHONY: install dev run clean lint help

# Default target
help:
	@echo "Turismo Nordeste Dashboard — Comandos disponíveis:"
	@echo ""
	@echo "  install    Instala dependências com uv"
	@echo "  dev        Configura ambiente de desenvolvimento completo"
	@echo "  run        Inicia o dashboard Streamlit"
	@echo "  lint       Verifica qualidade do código com ruff"
	@echo "  clean      Remove arquivos de cache"
	@echo "  help       Exibe esta mensagem"
	@echo ""

# Configura ambiente completo
dev:
	@echo "🚀 Configurando ambiente de desenvolvimento..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ .env criado a partir de .env.example"; \
	else \
		echo "⚠️  .env já existe, pulando..."; \
	fi
	@uv sync
	@echo ""
	@echo "🎉 Ambiente pronto!"
	@echo "   Execute: make run"
	@echo ""

# Instala dependências
install:
	@echo "Instalando dependências com uv..."
	uv sync

# Inicia o dashboard
run:
	@echo "Iniciando dashboard em http://localhost:8501 ..."
	uv run streamlit run app/frontend/main.py

# Lint
lint:
	@echo "Verificando código com ruff..."
	uv run ruff check app/

# Limpa cache
clean:
	@echo "Limpando arquivos temporários..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Limpeza concluída"
