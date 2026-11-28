FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
RUN addgroup --system trader && adduser --system --ingroup trader trader

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=trader:trader . .

RUN mkdir -p /app/data && chown trader:trader /app/data
USER trader
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)"

# One worker is deliberate: the reference paper broker owns in-process state
# and restores it from the SQLite audit trail after a restart.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
