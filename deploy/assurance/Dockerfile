FROM python:3.12-slim@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89
WORKDIR /app
COPY pyproject.toml README.md ./
COPY mathgraph ./mathgraph
COPY mathgraph_check ./mathgraph_check
COPY adapters ./adapters
RUN pip install --no-cache-dir . && mkdir -p /data && chown 10001:10001 /data
USER 10001:10001
VOLUME /data
EXPOSE 8766
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8766/health', timeout=3).read()"
ENTRYPOINT ["mathgraph-assure", "serve", "--database", "/data/assurance.sqlite", "--host", "0.0.0.0", "--port", "8766"]
