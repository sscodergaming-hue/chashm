# syntax=docker/dockerfile:1
# Chashm backend (accounts, plans, card-to-card payments, admin, AI proxy).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CHASHM_DATA_DIR=/data \
    CHASHM_DB=/data/chashm.db \
    CHASHM_UPLOADS=/data/receipts \
    CHASHM_PORT=8787

WORKDIR /app

COPY server/requirements.txt /app/server/requirements.txt
RUN pip install --no-cache-dir -r /app/server/requirements.txt

COPY server /app/server

RUN groupadd --system chashm \
    && useradd --system --gid chashm --home-dir /app --shell /usr/sbin/nologin chashm \
    && mkdir -p /data/receipts \
    && chown -R chashm:chashm /data /app

USER chashm
EXPOSE 8787
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/api/health', timeout=3)" || exit 1

# Create the first administrator from CHASHM_ADMIN_* when none exists, then
# serve with gunicorn. All state (SQLite + receipt images) lives in /data.
CMD ["sh", "-c", "python3 -m server.manage bootstrap-admin && exec gunicorn --bind 0.0.0.0:${CHASHM_PORT:-8787} --workers ${CHASHM_WORKERS:-2} --threads 4 --timeout 120 --access-logfile - server.wsgi:app"]
