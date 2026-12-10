FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /uvx /usr/local/bin/
ENV UV_LINK_MODE=copy PYTHONUNBUFFERED=1
WORKDIR /app

COPY . .
RUN uv sync --no-dev \
 && uv run python pulsenet/03_knowledge/fetch_standards.py \
 && uv run python pulsenet/01_network/prepare_data.py \
 && uv run pulsenet/07_evaluation/prepare_telelogs.py \
 && uv run python -c "import sys; sys.path.insert(0, 'pulsenet/03_knowledge'); import knowledge; knowledge.search('fiber cut')" \
 && uv run pulsenet/10_interface/api.py --help > /dev/null \
 && uv run pulsenet/02_mcp/network_mcp.py --help > /dev/null

CMD ["bash", "deploy/start.sh"]
